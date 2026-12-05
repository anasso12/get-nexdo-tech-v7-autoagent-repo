#!/usr/bin/env python3
"""scripts/verify_redirects.py

Production verification harness for the nexdo redirect migration.

Runs against the LIVE site — it does not trust the build output. Exits non-zero
if any mandatory check fails, so it can gate a deployment.

Usage:
    python scripts/verify_redirects.py --map worker/redirect-map.json
    python scripts/verify_redirects.py --map worker/redirect-map.json --sample 50
    python scripts/verify_redirects.py --map worker/redirect-map.json --all
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import json
import random
import re
import sys
import urllib.error
import urllib.request
from urllib.parse import urlparse

PROD = "https://nexdo.tech"
LEGACY = "https://get.nexdo.tech"
LOCALES = ("", "/ar", "/fr")
UA = "Mozilla/5.0 (compatible; nexdo-redirect-verifier/1.0; +https://nexdo.tech)"
TIMEOUT = 20


@dataclass
class Result:
    ok: bool
    detail: str


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Surface 3xx responses instead of following them."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_opener = urllib.request.build_opener(NoRedirect)


def head(url: str) -> tuple[int, dict[str, str]]:
    req = urllib.request.Request(url, method="GET", headers={"User-Agent": UA})
    try:
        with _opener.open(req, timeout=TIMEOUT) as resp:
            return resp.status, dict(resp.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers or {})


def check_redirect(source: str, expected_path: str, *, with_query: bool = True) -> Result:
    url = PROD + source
    if with_query:
        url += "?utm_source=verify&page=2"
    status, headers = head(url)

    if status != 301:
        return Result(False, f"{source}: expected 301, got {status}")

    location = headers.get("Location") or headers.get("location")
    if not location:
        return Result(False, f"{source}: 301 without Location header")

    parsed = urlparse(location)
    if parsed.netloc and parsed.netloc != "nexdo.tech":
        return Result(False, f"{source}: redirected off-canonical-host to {parsed.netloc}")

    if parsed.path.rstrip("/") != expected_path.rstrip("/"):
        return Result(False, f"{source}: expected {expected_path}, got {parsed.path}")

    if with_query and "utm_source=verify" not in (parsed.query or ""):
        return Result(False, f"{source}: query string not preserved ({parsed.query!r})")

    return Result(True, f"{source} -> {parsed.path}")


def check_no_chain(mapping: dict[str, str]) -> list[Result]:
    out = []
    for key, target in mapping.items():
        tkey = target.rstrip("/") or "/"
        if tkey in mapping or target in mapping:
            out.append(Result(False, f"chain: {key} -> {target}"))
    return out


def check_legacy_host(path: str = "/privacy-policy") -> Result:
    url = LEGACY + path + "?ref=legacy"
    status, headers = head(url)
    if status != 301:
        return Result(False, f"legacy host {path}: expected 301, got {status}")
    location = headers.get("Location") or headers.get("location") or ""
    parsed = urlparse(location)
    if parsed.netloc != "nexdo.tech":
        return Result(False, f"legacy host: Location host is {parsed.netloc!r}")
    if parsed.path.rstrip("/") != path.rstrip("/"):
        return Result(False, f"legacy host: path changed to {parsed.path!r}")
    if "ref=legacy" not in (parsed.query or ""):
        return Result(False, "legacy host: query string not preserved")
    return Result(True, f"{LEGACY}{path} -> {location}")


def check_status(url: str, expected: int) -> Result:
    status, _ = head(url)
    return Result(status == expected, f"{url}: expected {expected}, got {status}")


def check_sitemap() -> list[Result]:
    out = []
    status, _ = head(PROD + "/sitemap.xml")
    out.append(Result(status == 200, f"/sitemap.xml: got {status}"))
    if status != 200:
        return out

    req = urllib.request.Request(PROD + "/sitemap.xml", headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read().decode("utf-8", "replace")
    except Exception as exc:
        out.append(Result(False, f"/sitemap.xml unreadable: {exc}"))
        return out

    urls = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body)
    if not urls:
        out.append(Result(False, "/sitemap.xml contains no <loc> entries"))
        return out

    sample = random.sample(urls, min(25, len(urls)))
    for u in sample:
        status, _ = head(u)
        out.append(Result(status == 200, f"sitemap URL {u}: got {status}"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", default="worker/redirect-map.json")
    ap.add_argument("--sample", type=int, default=50, help="how many redirects to spot-check")
    ap.add_argument("--all", action="store_true", help="check every redirect")
    ap.add_argument("--workers", type=int, default=8, help="concurrent HTTP checks")
    args = ap.parse_args()

    with open(args.map, encoding="utf-8") as fh:
        mapping: dict[str, str] = json.load(fh)

    results: list[Result] = []
    results.extend(check_no_chain(mapping))

    keys = [k for k in mapping if not k.endswith(".html")]
    if not args.all:
        keys = random.sample(keys, min(args.sample, len(keys)))

    jobs = [(locale + key, locale + mapping[key]) for key in keys for locale in LOCALES]
    for alias in ("/developer-tools.html", "/ar/developer-tools.html", "/ar/security-tools.html", "/disclosure.html", "/security-tools.html"):
        jobs.append((alias, alias.removesuffix(".html")))

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        results.extend(pool.map(lambda j: check_redirect(j[0], j[1]), jobs))

    results.append(check_legacy_host())
    results.append(check_status(PROD + "/", 200))
    results.append(check_status(PROD + "/robots.txt", 200))
    results.append(check_status(PROD + "/ads.txt", 200))
    results.append(check_status(PROD + "/this-page-does-not-exist-nexdo-verify", 404))
    results.extend(check_sitemap())

    failed = [r for r in results if not r.ok]
    for r in results:
        if not r.ok or args.sample <= 50:
            print(("PASS " if r.ok else "FAIL ") + r.detail)

    print(f"\n{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print(f"{len(failed)} FAILED", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
