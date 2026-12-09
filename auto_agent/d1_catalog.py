#!/usr/bin/env python3
"""Export verified NEXDO catalog & articles to Cloudflare D1 SQL, audit integrity, and plan offload."""
from __future__ import annotations

import argparse
import html as html_lib
import json
import re
import sqlite3
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from bs4 import BeautifulSoup

try:
    from auto_agent.incremental_cache import StageCache, file_sha256, script_version
except ImportError:
    from incremental_cache import StageCache, file_sha256, script_version

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
STATE = ROOT / "auto_agent" / "state"
SCHEMA_SQL = ROOT / "worker" / "migrations" / "0001_catalog.sql"

LOCALES = ("en", "fr", "ar")
VERTICAL_KINDS = (
    ("pc", "published.json", "/apps/"),
    ("mobile", "mobile-published.json", "/mobile/apps/"),
    ("games", "games-published.json", "/games/apps/"),
    ("wordpress-plugins", "wordpress-plugins-published.json", "/wordpress-plugins/apps/"),
    ("ai-tools", "ai-tools-published.json", "/ai-tools/apps/"),
    ("mcp", "mcp-published.json", "/mcp/apps/"),
    ("browser-extensions", "browser-extensions-published.json", "/browser-extensions/apps/"),
    ("tv-apps", "tv-apps-published.json", "/tv-apps/apps/"),
)

CANON_APP_RX = re.compile(
    r"^/(?:(?:fr|ar)/)?(?:(?:mobile|games|wordpress-plugins|ai-tools|mcp|browser-extensions|tv-apps)/apps|apps)/[a-z0-9_-]+/$"
)
CANON_BLOG_RX = re.compile(r"^/(?:(?:fr|ar)/)?blog/[a-z0-9_-]+/$")
DATE_RX = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def sql_quote(val: Any) -> str:
    """Safely SQL-escape string literals for D1/SQLite."""
    if val is None:
        return "NULL"
    text = str(val).replace("'", "''")
    return f"'{text}'"


def _esc(val: Any) -> str:
    return html_lib.escape(str(val or ""), quote=True)


def _canonical_path(locale: str, prefix: str, slug: str) -> str:
    base = f"{prefix}{slug}/"
    return base if locale == "en" else f"/{locale}{base}"


def _valid_https(url: str) -> bool:
    try:
        p = urlparse(str(url or "").strip())
        return p.scheme == "https" and bool(p.hostname)
    except ValueError:
        return False


def _extract_html_app_fields(
    html_file: Path,
    expected_loc: str,
    vertical: str,
    canonical_path: str,
    cache: StageCache | None = None,
) -> dict[str, str]:
    """Read verified metadata, official links, logo, sections, date, and JSON-LD from an existing static page."""
    digest = ""
    cache_key = f"{canonical_path}|{vertical}"
    if cache is not None:
        digest = file_sha256(html_file)
        hit, payload = cache.match(cache_key, digest)
        if hit and isinstance(payload, dict):
            return payload
    raw = html_file.read_text(encoding="utf-8")
    soup = BeautifulSoup(raw, "html.parser")
    html_lang = (soup.html.get("lang", "") if soup.html else "")[:2] or expected_loc
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    h1_el = soup.find("h1")
    h1_text = h1_el.get_text(" ", strip=True) if h1_el else ""
    desc_tag = soup.find("meta", attrs={"name": "description"})
    meta_desc = (desc_tag.get("content") or "").strip() if desc_tag else ""

    # Official URL from verified publisher/download CTA
    official_url = ""
    for sel in (
        ".detail-buttons a.back-link[href]",
        ".detail-buttons a[href^='https://']",
        "[data-nexdo-source-card] a[href^='https://']",
        ".nexdo-platform-grid a[href^='https://']",
        "main a.v-primary[href^='https://']",
    ):
        for a in soup.select(sel):
            href = str(a.get("href") or "").strip()
            if _valid_https(href):
                official_url = href
                break
        if official_url:
            break

    # Logo URL from verified detail artwork
    logo_url = ""
    img_el = soup.select_one(".detail-media img[src], .v-detail-image img[src], .hero img[src]")
    if img_el:
        src = str(img_el.get("src") or "").strip()
        if src.startswith(("https://", "/assets/")):
            logo_url = src

    # Published date from <time> or JSON-LD (never fabricated)
    pub_date = ""
    time_el = soup.find("time")
    if time_el:
        cand = str(time_el.get("datetime") or "").strip()[:10]
        if DATE_RX.match(cand):
            pub_date = cand

    schema_json = ""
    for tag in soup.select('script[type="application/ld+json"]'):
        txt = (tag.string or tag.get_text() or "").strip()
        if not txt:
            continue
        try:
            obj = json.loads(txt)
        except ValueError:
            continue
        if isinstance(obj, dict):
            if not pub_date:
                cand = str(obj.get("datePublished") or "")[:10]
                if DATE_RX.match(cand):
                    pub_date = cand
            if tag.get("data-getnexdo-seo") == "v1" or obj.get("@type") in ("SoftwareApplication", "MobileApplication", "VideoGame"):
                schema_json = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
                if tag.get("data-getnexdo-seo") == "v1":
                    break

    # Extract prose sections cleanly when missing in JSON (e.g. legacy curated apps / verticals)
    summary = ""
    lead = soup.select_one(".detail-hero p, .v-detail-meta p, .v-lead")
    if lead:
        summary = lead.get_text(" ", strip=True)
    sections_text: list[tuple[str, str]] = []
    for h2 in soup.select("main .detail-copy h2, main .v-article h2"):
        heading = h2.get_text(" ", strip=True)
        sib = h2.find_next_sibling("p")
        if sib:
            sections_text.append((heading.lower(), sib.get_text(" ", strip=True)))

    benefits = ""
    install_guide = ""
    limitations = ""
    for heading, body in sections_text:
        if any(k in heading for k in ("why", "offer", "know", "pourquoi", "propose", "تقدم", "تعرف")):
            if not benefits:
                benefits = body
        elif any(k in heading for k in ("how to get", "install", "obtenir", "الحصول", "تثبيت")):
            if not install_guide:
                install_guide = body
        elif any(k in heading for k in ("limitation", "before installing", "about this", "avant", "حدود", "قبل التثبيت", "حول")):
            if not limitations:
                limitations = body
    if not summary and sections_text:
        summary = sections_text[0][1]

    # Category label from rendered metadata/badge
    cat_el = soup.select_one(".detail-meta .badge, .v-kicker, .hero .badge, meta[name='keywords']")
    cat_guess = ""
    if cat_el:
        cat_guess = str(cat_el.get("content") or cat_el.get_text(" ", strip=True) or "").split(",")[0].strip()

    if not schema_json:
        schema_json = json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "SoftwareApplication",
                "name": h1_text or canonical_path.strip("/").split("/")[-1],
                "applicationCategory": cat_guess or vertical,
                "url": f"https://nexdo.tech{canonical_path}",
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )

    result = {
        "html_lang": html_lang,
        "title": title or (f"{h1_text} | NEXDO" if h1_text else canonical_path),
        "meta_description": meta_desc or summary[:240],
        "summary": summary,
        "benefits": benefits,
        "install_guide": install_guide,
        "limitations": limitations,
        "official_url": official_url,
        "logo_url": logo_url,
        "published_date": pub_date,
        "schema_json": schema_json,
        "category": cat_guess or vertical,
    }
    if cache is not None and digest:
        cache.update(cache_key, digest, result)
    return result


def collect_records(state_dir: Path = STATE, site_dir: Path = SITE) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Collect verified EN/FR/AR app and blog records backed by actual catalog pages."""
    cache = StageCache("d1_catalog_html", script_version(Path(__file__), "v1")) if site_dir.resolve() == SITE.resolve() else None
    app_rows: dict[str, dict[str, str]] = {}
    for vertical, filename, prefix in VERTICAL_KINDS:
        path = state_dir / filename
        if not path.is_file():
            continue
        items = json.loads(path.read_text(encoding="utf-8"))
        for item in items:
            slug = str(item.get("slug") or "").strip()
            if not slug:
                continue
            copy_map = item.get("copy") or {}
            pub_date = ""
            for df in (
                item.get("selected_date"),
                item.get("discovered_at"),
                (item.get("last_release") or "")[:10],
                (item.get("last_push") or "")[:10],
            ):
                cand = str(df or "").strip()[:10]
                if DATE_RX.match(cand):
                    pub_date = cand
                    break
            official_url = str(
                item.get("release_url")
                or item.get("source_url")
                or item.get("url")
                or item.get("repo_url")
                or ""
            ).strip()
            logo_url = str(item.get("logo_url") or item.get("image") or "").strip()
            category = str(item.get("category") or vertical).strip()
            name = str(item.get("name") or slug).strip()
            desc_fallback = str(item.get("description") or "").strip()
            for loc in LOCALES:
                canon = _canonical_path(loc, prefix, slug)
                html_file = site_dir / canon.strip("/") / "index.html"
                if not html_file.is_file():
                    continue
                parsed = _extract_html_app_fields(html_file, loc, vertical, canon, cache=cache)
                loc_copy = copy_map.get(loc) if isinstance(copy_map.get(loc), dict) else {}
                title = str(loc_copy.get("title") or parsed["title"] or f"{name} | NEXDO").strip()
                if title and not title.endswith("NEXDO"):
                    title = f"{title} | NEXDO"
                meta_desc = str(
                    loc_copy.get("meta_description") or loc_copy.get("summary") or parsed["meta_description"] or desc_fallback
                ).strip()[:280]
                summary = str(loc_copy.get("summary") or parsed["summary"] or desc_fallback).strip()
                benefits = str(loc_copy.get("benefits") or loc_copy.get("why") or parsed["benefits"] or "").strip()
                install_guide = str(loc_copy.get("install") or parsed["install_guide"] or "").strip()
                limitations = str(loc_copy.get("limitations") or loc_copy.get("caution") or parsed["limitations"] or "").strip()
                row_date = pub_date or parsed["published_date"]
                row_official = official_url if _valid_https(official_url) else parsed["official_url"]
                row_logo = logo_url or parsed["logo_url"]
                app_rows[canon] = {
                    "slug": slug,
                    "locale": loc,
                    "vertical": vertical,
                    "category": category,
                    "canonical_path": canon,
                    "title": title,
                    "meta_description": meta_desc,
                    "summary": summary,
                    "benefits": benefits,
                    "install_guide": install_guide,
                    "limitations": limitations,
                    "official_url": row_official,
                    "logo_url": row_logo,
                    "schema_json": parsed["schema_json"],
                    "published_date": row_date,
                }

    # Include legacy curated static app pages (e.g. initial desktop suite) absent from state JSON
    for html_file in sorted(site_dir.glob("**/apps/*/index.html")):
        rel_parts = html_file.relative_to(site_dir).parts
        loc = rel_parts[0] if rel_parts[0] in ("fr", "ar") else "en"
        canon = "/" + html_file.relative_to(site_dir).parent.as_posix() + "/"
        if canon in app_rows or not CANON_APP_RX.match(canon):
            continue
        prefix_parts = rel_parts[1:-2] if loc != "en" else rel_parts[:-2]
        vertical = "pc" if prefix_parts == ("apps",) else prefix_parts[0]
        slug = rel_parts[-2]
        parsed = _extract_html_app_fields(html_file, loc, vertical, canon, cache=cache)
        app_rows[canon] = {
            "slug": slug,
            "locale": loc,
            "vertical": vertical,
            "category": parsed["category"],
            "canonical_path": canon,
            "title": parsed["title"],
            "meta_description": parsed["meta_description"],
            "summary": parsed["summary"],
            "benefits": parsed["benefits"],
            "install_guide": parsed["install_guide"],
            "limitations": parsed["limitations"],
            "official_url": parsed["official_url"],
            "logo_url": parsed["logo_url"],
            "schema_json": parsed["schema_json"],
            "published_date": parsed["published_date"],
        }

    article_rows: dict[str, dict[str, str]] = {}
    blog_path = state_dir / "blog-published.json"
    if blog_path.is_file():
        for post in json.loads(blog_path.read_text(encoding="utf-8")):
            slug = str(post.get("slug") or "").strip()
            if not slug:
                continue
            copy_map = post.get("copy") or {}
            raw_date = str(post.get("date") or "").strip()[:10]
            pub_date = raw_date if DATE_RX.match(raw_date) else ""
            art_key = str(post.get("art") or "ai")
            for loc in LOCALES:
                canon = _canonical_path(loc, "/blog/", slug)
                html_file = site_dir / canon.strip("/") / "index.html"
                if not html_file.is_file():
                    continue
                loc_copy = copy_map.get(loc) if isinstance(copy_map.get(loc), dict) else {}
                title = str(loc_copy.get("title") or slug).strip()
                meta_desc = str(loc_copy.get("description") or title).strip()[:280]
                parts: list[str] = []
                if loc_copy.get("intro"):
                    parts.append(f"<p>{_esc(loc_copy.get('intro'))}</p>")
                sections = loc_copy.get("sections") or []
                for idx, sec in enumerate(sections):
                    if isinstance(sec, dict):
                        parts.append(f"<section><h2>{_esc(sec.get('heading', ''))}</h2><p>{_esc(sec.get('body', ''))}</p></section>")
                    if idx == 1:
                        compare_light = f"/assets/blog-compare-{slug}-light.svg"
                        compare_dark = f"/assets/blog-compare-{slug}-dark.svg"
                        if (site_dir / compare_light.lstrip("/")).is_file():
                            parts.append(
                                f'<figure><span class="blog-art"><img class="blog-art-dark" src="{_esc(compare_dark)}" width="1200" height="630" alt="{_esc(loc_copy.get("mid_alt") or title)}">'
                                f'<img class="blog-art-light" src="{_esc(compare_light)}" width="1200" height="630" alt="{_esc(loc_copy.get("mid_alt") or title)}"></span></figure>'
                            )
                if not sections and loc_copy.get("legacy_url"):
                    parts.append(
                        f'<p><a href="{_esc(loc_copy.get("legacy_url"))}">{_esc(loc_copy.get("legacy_label") or loc_copy.get("title"))}</a></p>'
                    )
                if post.get("tools"):
                    tool_items = "".join(
                        f'<li><a href="{_esc(("" if loc == "en" else "/" + loc) + t.get("path", ""))}">{_esc(t.get("name", ""))}</a> — {_esc(t.get("platform", ""))}</li>'
                        for t in post["tools"]
                        if isinstance(t, dict)
                    )
                    src_items = "".join(
                        f'<li><a href="{_esc(t.get("source", ""))}" rel="noopener noreferrer">{_esc(t.get("name", ""))}</a></li>'
                        for t in post["tools"]
                        if isinstance(t, dict) and _valid_https(str(t.get("source", "")))
                    )
                    if tool_items:
                        parts.append(f"<section><h2>{_esc('Outils comparés' if loc == 'fr' else 'الأدوات المقارنة' if loc == 'ar' else 'Tools compared')}</h2><ul>{tool_items}</ul></section>")
                    if src_items:
                        parts.append(f"<section><h2>{_esc('Sources et vérification' if loc == 'fr' else 'المصادر والتحقق' if loc == 'ar' else 'Sources and verification')}</h2><ul>{src_items}</ul></section>")
                if loc_copy.get("conclusion"):
                    parts.append(f"<p>{_esc(loc_copy['conclusion'])}</p>")
                article_rows[canon] = {
                    "slug": slug,
                    "locale": loc,
                    "canonical_path": canon,
                    "title": title,
                    "meta_description": meta_desc,
                    "body_html": "".join(parts),
                    "cover_light": f"/assets/blog-{art_key}-light.svg",
                    "cover_dark": f"/assets/blog-{art_key}-dark.svg",
                    "published_date": pub_date,
                }
    if cache is not None:
        cache.prune({f"{k}|{r['vertical']}" for k, r in app_rows.items()})
        cache.save()
    return list(app_rows.values()), list(article_rows.values())


def audit_export(apps: list[dict[str, str]], articles: list[dict[str, str]], site_dir: Path = SITE) -> dict[str, Any]:
    """Audit exported catalog rows for parity, safety, URLs, and schema completeness."""
    problems: list[str] = []
    seen_app_canons: set[str] = set()
    seen_blog_canons: set[str] = set()
    by_vertical: Counter[str] = Counter()
    by_locale: Counter[str] = Counter()

    for r in apps:
        c = r["canonical_path"]
        if c in seen_app_canons:
            problems.append(f"Duplicate app canonical_path: {c}")
        seen_app_canons.add(c)
        if not CANON_APP_RX.match(c):
            problems.append(f"Invalid app canonical_path: {c}")
        if not (site_dir / c.strip("/") / "index.html").is_file():
            problems.append(f"Missing static HTML for exported app: {c}")
        if not r["summary"]:
            problems.append(f"Missing summary: {c}")
        if not _valid_https(r["official_url"]):
            problems.append(f"Missing/invalid official HTTPS url: {c}")
        if "<script" in (r["summary"] + r["benefits"] + r["install_guide"] + r["limitations"]).lower():
            problems.append(f"Unsafe script tag in app text: {c}")
        by_vertical[r["vertical"]] += 1
        by_locale[r["locale"]] += 1

    for r in articles:
        c = r["canonical_path"]
        if c in seen_blog_canons:
            problems.append(f"Duplicate article canonical_path: {c}")
        seen_blog_canons.add(c)
        if not CANON_BLOG_RX.match(c):
            problems.append(f"Invalid article canonical_path: {c}")
        if not (site_dir / c.strip("/") / "index.html").is_file():
            problems.append(f"Missing static HTML for exported article: {c}")
        if not r["body_html"].strip():
            problems.append(f"Empty article body_html: {c}")
        if "<script" in r["body_html"].lower():
            problems.append(f"Unsafe script tag in article body_html: {c}")
        if not (site_dir / r["cover_light"].lstrip("/")).is_file() or not (site_dir / r["cover_dark"].lstrip("/")).is_file():
            problems.append(f"Missing article cover SVG: {c}")
        by_locale[f"blog:{r['locale']}"] += 1

    static_apps = sum(1 for _ in site_dir.glob("**/apps/*/index.html"))
    static_blogs = sum(1 for _ in site_dir.glob("**/blog/*/index.html"))
    return {
        "apps_exported": len(apps),
        "articles_exported": len(articles),
        "static_app_pages": static_apps,
        "static_blog_pages": static_blogs,
        "apps_reconciled": len(apps) == static_apps,
        "articles_reconciled": len(articles) == static_blogs,
        "by_vertical": dict(sorted(by_vertical.items())),
        "by_locale": dict(sorted(by_locale.items())),
        "problems": problems,
    }


def render_app_upsert(r: dict[str, str]) -> str:
    return (
        "INSERT INTO apps (slug,locale,vertical,category,canonical_path,title,meta_description,"
        "summary,benefits,install_guide,limitations,official_url,logo_url,schema_json,published_date) "
        f"VALUES ({sql_quote(r['slug'])},{sql_quote(r['locale'])},{sql_quote(r['vertical'])},"
        f"{sql_quote(r['category'])},{sql_quote(r['canonical_path'])},{sql_quote(r['title'])},"
        f"{sql_quote(r['meta_description'])},{sql_quote(r['summary'])},{sql_quote(r['benefits'])},"
        f"{sql_quote(r['install_guide'])},{sql_quote(r['limitations'])},{sql_quote(r['official_url'])},"
        f"{sql_quote(r['logo_url'])},{sql_quote(r['schema_json'])},{sql_quote(r['published_date'])}) "
        "ON CONFLICT(canonical_path) DO UPDATE SET "
        "vertical=excluded.vertical,category=excluded.category,title=excluded.title,"
        "meta_description=excluded.meta_description,summary=excluded.summary,"
        "benefits=excluded.benefits,install_guide=excluded.install_guide,limitations=excluded.limitations,"
        "official_url=excluded.official_url,logo_url=excluded.logo_url,schema_json=excluded.schema_json,"
        "published_date=excluded.published_date;"
    )


def render_article_upsert(r: dict[str, str]) -> str:
    return (
        "INSERT INTO articles (slug,locale,canonical_path,title,meta_description,"
        "body_html,cover_light,cover_dark,published_date) "
        f"VALUES ({sql_quote(r['slug'])},{sql_quote(r['locale'])},{sql_quote(r['canonical_path'])},"
        f"{sql_quote(r['title'])},{sql_quote(r['meta_description'])},{sql_quote(r['body_html'])},"
        f"{sql_quote(r['cover_light'])},{sql_quote(r['cover_dark'])},{sql_quote(r['published_date'])}) "
        "ON CONFLICT(canonical_path) DO UPDATE SET "
        "title=excluded.title,meta_description=excluded.meta_description,body_html=excluded.body_html,"
        "cover_light=excluded.cover_light,cover_dark=excluded.cover_dark,published_date=excluded.published_date;"
    )


def render_sql(apps: list[dict[str, str]], articles: list[dict[str, str]]) -> str:
    """Render deterministic idempotent SQLite/D1 UPSERT statements."""
    lines = ["-- Generated by auto_agent/d1_catalog.py"]
    lines.extend(render_app_upsert(r) for r in apps)
    lines.extend(render_article_upsert(r) for r in articles)
    return "\n".join(lines) + "\n"


def verify_sqlite(sql_text: str, schema_path: Path = SCHEMA_SQL) -> tuple[int, int]:
    """Load schema + generated SQL into sqlite3 to verify integrity cleanly."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.executescript(schema_path.read_text(encoding="utf-8"))
        conn.executescript(sql_text)
        apps_n = conn.execute("SELECT COUNT(*) FROM apps").fetchone()[0]
        art_n = conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
        return int(apps_n), int(art_n)
    finally:
        conn.close()


def plan_static_offload(apps: list[dict[str, str]], keep_days: int = 7, site_dir: Path = SITE) -> dict[str, Any]:
    """Identify older detail pages safely backed by D1 that can be pruned from Static Assets."""
    cutoff = (datetime.now(timezone.utc).date() - timedelta(days=keep_days)).isoformat()
    offloadable = []
    retained = 0
    for row in apps:
        html_file = site_dir / row["canonical_path"].strip("/") / "index.html"
        if not html_file.is_file():
            continue
        if row["published_date"] and row["published_date"] < cutoff:
            offloadable.append(row["canonical_path"])
        else:
            retained += 1
    return {
        "cutoff_date": cutoff,
        "d1_backed_static_pages": retained + len(offloadable),
        "offloadable_static_pages": len(offloadable),
        "retained_recent_pages": retained,
        "sample_offload_paths": offloadable[:10],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="NEXDO Cloudflare D1 catalog migration utility")
    ap.add_argument("--export-sql", help="Write idempotent D1 UPSERT SQL file")
    ap.add_argument("--verify-sqlite", action="store_true", help="Verify schema + SQL inside sqlite3")
    ap.add_argument("--plan-offload", action="store_true", help="Report detail pages safe to serve from D1")
    ap.add_argument("--audit-json", help="Write full Phase 3 exporter audit JSON")
    ap.add_argument("--strict", action="store_true", help="Fail if any exporter audit problem is found")
    ap.add_argument("--keep-days", type=int, default=7, help="Recent days of static detail HTML kept at edge")
    args = ap.parse_args()

    apps, articles = collect_records()
    audit = audit_export(apps, articles)
    if args.audit_json:
        out_a = Path(args.audit_json)
        out_a.parent.mkdir(parents=True, exist_ok=True)
        out_a.write_text(json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("D1 EXPORT AUDIT:", json.dumps({k: v for k, v in audit.items() if k != "problems"}, ensure_ascii=False))
    if audit["problems"]:
        print(f"D1 EXPORT PROBLEMS ({len(audit['problems'])}):", audit["problems"][:10])
        if args.strict:
            return 1

    sql_text = render_sql(apps, articles)
    if args.export_sql:
        out = Path(args.export_sql)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(sql_text, encoding="utf-8")
        print(f"D1 EXPORT: {len(apps)} app rows, {len(articles)} article rows -> {out}")
    if args.verify_sqlite or not args.export_sql:
        a_cnt, b_cnt = verify_sqlite(sql_text)
        print(f"D1 SQLITE VERIFY PASS: apps={a_cnt}, articles={b_cnt}")
    if args.plan_offload:
        plan = plan_static_offload(apps, keep_days=args.keep_days)
        print("D1 OFFLOAD PLAN:", json.dumps(plan))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
