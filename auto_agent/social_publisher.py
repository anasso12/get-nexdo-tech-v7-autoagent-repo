"""Queue newly live canonical app pages and publish to explicitly enabled brand channels."""
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

import requests
from bs4 import BeautifulSoup
from requests_oauthlib import OAuth1

BASE = "https://nexdo.tech"
NETWORKS = ("facebook", "reddit", "discord", "telegram", "x")
APP_ROUTE = re.compile(r"/(?:(?:mobile|games|tv-apps|wordpress-plugins|ai-tools|mcp|browser-extensions)/)?apps/[^/]+/")
REQUIRED = {
    "facebook": ("FB_PAGE_ID", "FB_PAGE_TOKEN", "FB_GRAPH_VERSION"),
    "reddit": ("REDDIT_CLIENT_ID", "REDDIT_CLIENT_SECRET", "REDDIT_REFRESH_TOKEN", "REDDIT_SUBREDDIT", "REDDIT_USER_AGENT"),
    "discord": ("DISCORD_WEBHOOK_URL",),
    "telegram": ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"),
    "x": ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_SECRET"),
}
STATE = Path(os.environ.get("SOCIAL_STATE_DIR", ".")) / "social-state.json"
SESSION = requests.Session()
SESSION.headers["User-Agent"] = "NEXDO-SocialPublisher/1.0"

def utc():
    return dt.datetime.now(dt.timezone.utc)

def save(state):
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    # Durable write before and after every external request; no blind retry of an unknown outcome.
    for args in (["add", STATE.name], ["commit", "-m", "social: checkpoint queue"], ["push", "origin", "HEAD:refs/heads/nexdo-social-state"]):
        subprocess.run(["git", "-C", str(STATE.parent), *args], check=True)

def live_urls():
    r = SESSION.get(BASE + "/sitemap.xml", timeout=30)
    r.raise_for_status()
    if r.url != BASE + "/sitemap.xml":
        raise RuntimeError("Unexpected sitemap redirect")
    root = ET.fromstring(r.content)
    urls = set()
    for loc in root.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
        url = (loc.text or "").strip()
        parsed = urlsplit(url)
        if parsed.scheme == "https" and parsed.netloc == "nexdo.tech" and not parsed.query and not parsed.fragment and APP_ROUTE.fullmatch(parsed.path):
            urls.add(url)
    if not urls:
        raise RuntimeError("Empty live app sitemap")
    return urls

def metadata(url):
    r = SESSION.get(url, timeout=25, allow_redirects=False)
    if r.status_code != 200:
        return None
    soup = BeautifulSoup(r.content, "html.parser")
    c = soup.select_one('head link[rel="canonical"]')
    robots = soup.select_one('head meta[name="robots"]')
    if not c or c.get("href") != url or (robots and "noindex" in robots.get("content", "").lower()):
        return None
    title = soup.select_one('head meta[property="og:title"]')
    desc = soup.select_one('head meta[name="description"]')
    name = (title.get("content", "") if title else "").split("| NEXDO")[0].strip()
    summary = " ".join((desc.get("content", "") if desc else "").split())
    if not name or not summary:
        return None
    return name[:160], summary[:500]

def request_post(url, **kwargs):
    try:
        r = SESSION.post(url, timeout=30, allow_redirects=False, **kwargs)
    except requests.RequestException:
        return "unknown", "", 0
    if r.status_code == 429:
        try:
            wait = max(60, int(float(r.headers.get("Retry-After", "3600"))))
        except ValueError:
            wait = 3600
        return "pending", "429", wait
    if not 200 <= r.status_code < 300:
        return ("unknown" if r.status_code >= 500 else "blocked"), str(r.status_code), 0
    try:
        body = r.json()
    except ValueError:
        return "unknown", "", 0
    return "ok", body, 0

def send(network, name, desc, url):
    env = os.environ
    full = f"{name}\n\n{desc}\n\nExplore the app on NEXDO: {url}"
    if network == "facebook":
        status, data, wait = request_post(
            f"https://graph.facebook.com/{env['FB_GRAPH_VERSION']}/{env['FB_PAGE_ID']}/feed",
            data={"message": f"{name}\n\n{desc}", "link": url, "access_token": env["FB_PAGE_TOKEN"]})
        receipt = data.get("id") if status == "ok" else None
    elif network == "discord":
        endpoint = env["DISCORD_WEBHOOK_URL"]
        if urlsplit(endpoint).netloc != "discord.com" or urlsplit(endpoint).scheme != "https" or not urlsplit(endpoint).path.startswith("/api/webhooks/"):
            return "blocked", "invalid webhook", 0
        status, data, wait = request_post(endpoint, params={"wait": "true"}, json={"content": full, "allowed_mentions": {"parse": []}, "flags": 4})
        receipt = data.get("id") if status == "ok" else None
    elif network == "telegram":
        status, data, wait = request_post(
            f"https://api.telegram.org/bot{env['TELEGRAM_BOT_TOKEN']}/sendMessage",
            json={"chat_id": env["TELEGRAM_CHAT_ID"], "text": full, "link_preview_options": {"is_disabled": True}})
        receipt = data.get("result", {}).get("message_id") if status == "ok" and data.get("ok") else None
    elif network == "x":
        auth = OAuth1(env["X_API_KEY"], env["X_API_SECRET"], env["X_ACCESS_TOKEN"], env["X_ACCESS_SECRET"])
        # Conservatively stay below weighted length; one official URL, no mentions.
        text = f"{name[:65]} — {desc[:95]}\n{url}"
        status, data, wait = request_post("https://api.x.com/2/tweets", auth=auth, json={"text": text})
        receipt = data.get("data", {}).get("id") if status == "ok" else None
    elif network == "reddit":
        headers = {"User-Agent": env["REDDIT_USER_AGENT"]}
        status, data, wait = request_post("https://www.reddit.com/api/v1/access_token",
            auth=(env["REDDIT_CLIENT_ID"], env["REDDIT_CLIENT_SECRET"]), headers=headers,
            data={"grant_type": "refresh_token", "refresh_token": env["REDDIT_REFRESH_TOKEN"]})
        if status != "ok":
            # Auth cannot have created a post; safe to defer transient failures.
            return ("pending", "auth unavailable", max(wait, 3600)) if status in ("unknown", "pending") else (status, data, wait)
        token = data.get("access_token")
        if not token:
            return "blocked", "missing Reddit access token", 0
        headers["Authorization"] = "Bearer " + token
        status, data, wait = request_post("https://oauth.reddit.com/api/submit", headers=headers,
            data={"api_type": "json", "kind": "link", "sr": env["REDDIT_SUBREDDIT"], "title": name, "url": url, "resubmit": "false", "sendreplies": "false"})
        if status == "ok":
            result = data.get("json", {})
            if result.get("errors"):
                return "blocked", "Reddit rejected submission; review rules", 0
            receipt = result.get("data", {}).get("name") or result.get("data", {}).get("id")
        else:
            receipt = None
    if status == "ok":
        return ("sent", str(receipt), 0) if receipt else ("unknown", "no receipt", 0)
    return status, str(data), wait

def main():
    enabled = {n for n in NETWORKS if os.getenv("SOCIAL_" + n.upper() + "_ENABLED") == "true"}
    if not enabled:
        print("No explicitly enabled destinations; no state change.")
        return
    configured = {n for n in enabled if all(os.getenv(key) for key in REQUIRED[n])}
    for n in sorted(enabled - configured):
        print(f"{n}: missing required configuration")
    live = live_urls()
    if not STATE.exists():
        save({"baseline": sorted(live), "queue": {}})
        print(f"Initialized baseline of {len(live)} existing apps; no historical posts.")
        return
    state = json.loads(STATE.read_text(encoding="utf-8"))
    queue = state["queue"]
    new = live - set(state["baseline"]) - set(queue)
    for url in sorted(new):
        queue[url] = {"discovered": utc().isoformat(), "channels": {n: {"status": "pending"} for n in NETWORKS}}
    if new:
        save(state)
    today = utc().date().isoformat()
    now = int(time.time())
    for n in NETWORKS:
        if n not in configured:
            continue
        cap = int(os.getenv("SOCIAL_" + n.upper() + "_DAILY_LIMIT") or "10")
        if not 0 < cap <= 140:
            print(f"{n}: invalid daily limit")
            continue
        entries = [entry["channels"][n] for entry in queue.values()]
        if any(e["status"] in ("sending", "unknown", "blocked") for e in entries):
            print(f"{n}: paused for operator reconciliation")
            continue
        remaining = cap - sum(e["status"] == "sent" and e.get("date") == today for e in entries)
        if remaining <= 0:
            continue
        if any(e.get("retry_at", 0) > now for e in entries):
            continue
        sent_this_run = 0
        for url, entry in sorted(queue.items(), key=lambda kv: (kv[1]["discovered"], kv[0])):
            channel = entry["channels"][n]
            if channel["status"] != "pending" or url not in live:
                continue
            try:
                info = metadata(url)
            except requests.RequestException:
                continue
            if not info:
                continue
            channel.update(status="sending", date=today)
            save(state)
            try:
                status, receipt, wait = send(n, *info, url)
            except Exception:
                status, receipt, wait = "unknown", "unexpected response", 0
            channel.update(status=status, receipt=receipt, retry_at=int(time.time()) + wait if wait else 0)
            save(state)
            print(n, status, url)
            if status != "sent":
                break
            sent_this_run += 1
            if sent_this_run >= min(2, remaining):
                break
            time.sleep(30)  # Pace accepted posts; never bypass a platform restriction.
    print(f"New live pages: {len(new)}; tracked pages: {len(queue)}")

if __name__ == "__main__":
    main()
