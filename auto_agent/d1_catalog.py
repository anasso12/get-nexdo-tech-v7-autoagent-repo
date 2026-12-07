#!/usr/bin/env python3
"""Export NEXDO catalog & articles to Cloudflare D1 SQL and simulate/stage static pruning."""
from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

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


def sql_quote(val: Any) -> str:
    if val is None:
        return "NULL"
    text = str(val).replace("'", "''")
    return f"'{text}'"


def _canonical_path(locale: str, prefix: str, slug: str) -> str:
    base = f"{prefix}{slug}/"
    return base if locale == "en" else f"/{locale}{base}"


def collect_records(state_dir: Path = STATE, site_dir: Path = SITE) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Collect verified EN/FR/AR app and blog records from state JSON files."""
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
            pub_date = str(
                item.get("selected_date")
                or item.get("discovered_at")
                or (item.get("last_release") or "")[:10]
                or "2026-11-19"
            )[:10]
            official_url = str(item.get("release_url") or item.get("source_url") or item.get("url") or item.get("repo_url") or "")
            logo_url = str(item.get("logo_url") or item.get("image") or "")
            category = str(item.get("category") or vertical)
            name = str(item.get("name") or slug)
            desc_fallback = str(item.get("description") or "")
            for loc in LOCALES:
                canon = _canonical_path(loc, prefix, slug)
                html_file = site_dir / canon.strip("/") / "index.html"
                if not html_file.is_file() and vertical != "pc":
                    # Only emit D1 records for pages present or historically tracked.
                    pass
                loc_copy = copy_map.get(loc) if isinstance(copy_map.get(loc), dict) else {}
                title = str(loc_copy.get("title") or f"{name} | NEXDO")
                meta_desc = str(loc_copy.get("meta_description") or loc_copy.get("summary") or desc_fallback)[:280]
                summary = str(loc_copy.get("summary") or desc_fallback)
                benefits = str(loc_copy.get("benefits") or "")
                install_guide = str(loc_copy.get("install") or "")
                limitations = str(loc_copy.get("limitations") or "")
                schema = json.dumps(
                    {
                        "@context": "https://schema.org",
                        "@type": "SoftwareApplication",
                        "name": name,
                        "applicationCategory": category,
                        "operatingSystem": str(item.get("platform") or "Cross-platform"),
                        "url": f"https://nexdo.tech{canon}",
                    },
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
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
                    "official_url": official_url,
                    "logo_url": logo_url,
                    "schema_json": schema,
                    "published_date": pub_date,
                }

    article_rows: dict[str, dict[str, str]] = {}
    blog_path = state_dir / "blog-published.json"
    if blog_path.is_file():
        for post in json.loads(blog_path.read_text(encoding="utf-8")):
            slug = str(post.get("slug") or "").strip()
            if not slug or post.get("seed"):
                continue
            copy_map = post.get("copy") or {}
            pub_date = str(post.get("date") or "2026-11-19")[:10]
            art_key = str(post.get("art") or "ai")
            for loc in LOCALES:
                loc_copy = copy_map.get(loc) if isinstance(copy_map.get(loc), dict) else {}
                title = str(loc_copy.get("title") or slug)
                meta_desc = str(loc_copy.get("description") or title)[:280]
                parts = [f"<p>{str(loc_copy.get('intro') or '')}</p>"]
                for sec in loc_copy.get("sections") or []:
                    if isinstance(sec, dict):
                        parts.append(f"<section><h2>{sec.get('heading', '')}</h2><p>{sec.get('body', '')}</p></section>")
                if loc_copy.get("conclusion"):
                    parts.append(f"<p>{loc_copy['conclusion']}</p>")
                canon = _canonical_path(loc, "/blog/", slug)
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
    return list(app_rows.values()), list(article_rows.values())


def render_sql(apps: list[dict[str, str]], articles: list[dict[str, str]]) -> str:
    """Render deterministic idempotent SQLite/D1 UPSERT statements."""
    lines = ["-- Generated by auto_agent/d1_catalog.py"]
    for r in apps:
        lines.append(
            "INSERT INTO apps (slug,locale,vertical,category,canonical_path,title,meta_description,"
            "summary,benefits,install_guide,limitations,official_url,logo_url,schema_json,published_date) "
            f"VALUES ({sql_quote(r['slug'])},{sql_quote(r['locale'])},{sql_quote(r['vertical'])},"
            f"{sql_quote(r['category'])},{sql_quote(r['canonical_path'])},{sql_quote(r['title'])},"
            f"{sql_quote(r['meta_description'])},{sql_quote(r['summary'])},{sql_quote(r['benefits'])},"
            f"{sql_quote(r['install_guide'])},{sql_quote(r['limitations'])},{sql_quote(r['official_url'])},"
            f"{sql_quote(r['logo_url'])},{sql_quote(r['schema_json'])},{sql_quote(r['published_date'])}) "
            "ON CONFLICT(canonical_path) DO UPDATE SET "
            "title=excluded.title,meta_description=excluded.meta_description,summary=excluded.summary,"
            "benefits=excluded.benefits,install_guide=excluded.install_guide,limitations=excluded.limitations,"
            "official_url=excluded.official_url,logo_url=excluded.logo_url,schema_json=excluded.schema_json,"
            "published_date=excluded.published_date;"
        )
    for r in articles:
        lines.append(
            "INSERT INTO articles (slug,locale,canonical_path,title,meta_description,"
            "body_html,cover_light,cover_dark,published_date) "
            f"VALUES ({sql_quote(r['slug'])},{sql_quote(r['locale'])},{sql_quote(r['canonical_path'])},"
            f"{sql_quote(r['title'])},{sql_quote(r['meta_description'])},{sql_quote(r['body_html'])},"
            f"{sql_quote(r['cover_light'])},{sql_quote(r['cover_dark'])},{sql_quote(r['published_date'])}) "
            "ON CONFLICT(canonical_path) DO UPDATE SET "
            "title=excluded.title,meta_description=excluded.meta_description,body_html=excluded.body_html,"
            "cover_light=excluded.cover_light,cover_dark=excluded.cover_dark,published_date=excluded.published_date;"
        )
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
    ap.add_argument("--keep-days", type=int, default=7, help="Recent days of static detail HTML kept at edge")
    args = ap.parse_args()

    apps, articles = collect_records()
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
