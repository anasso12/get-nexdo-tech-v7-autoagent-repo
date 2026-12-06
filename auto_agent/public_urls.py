#!/usr/bin/env python3
"""Stage public SEO URLs and generate scalable Worker redirect map.

Source slugs and publisher IDs stay intact in git for existing agents and
audits. Redirects live in ``worker/redirect-map.json``, imported by
``worker/redirects.mjs`` and bundled into the Worker — eliminating the
Cloudflare 2,000-rule ``_redirects`` ceiling while keeping static assets
served directly by Cloudflare without unnecessary Worker invocations.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import sys
from typing import Iterable
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
BASE = "https://nexdo.tech"

# --------------------------------------------------------------------------
# Limits (verified against Cloudflare docs, 2026-12-04)
# --------------------------------------------------------------------------

#: Cloudflare's hard cap on `_redirects` static rules (Free & Paid).
REDIRECTS_FILE_STATIC_CAP = 2_000

#: Workers Free & Paid: 64 MiB uncompressed bundle.
WORKER_BUNDLE_LIMIT_BYTES = 64 * 1024 * 1024

#: Warn well before the bundle limit becomes a problem.
BUNDLE_WARN_RATIO = 0.70

LOCALES = ("ar", "fr")
DEFAULT_MAP_PATH = ROOT / "worker" / "redirect-map.json"


class RedirectError(RuntimeError):
    """Raised when the redirect graph is unsafe to deploy."""


@dataclass
class RedirectBuildResult:
    mapping: dict[str, str]
    source_rules: int
    collapsed_loops: int
    dropped_self: int
    dropped_slash_variants: int
    warnings: list[str] = field(default_factory=list)

    @property
    def entries(self) -> int:
        return len(self.mapping)

    @property
    def compression_ratio(self) -> float:
        if not self.source_rules:
            return 1.0
        return self.source_rules / max(self.entries, 1)


# --------------------------------------------------------------------------
# Normalisation
# --------------------------------------------------------------------------

def _normalize(path: str) -> str:
    """Normalise a lookup path: leading slash, no trailing slash, no query/fragment."""
    path = path.split("?", 1)[0].split("#", 1)[0].strip()
    if not path.startswith("/"):
        path = "/" + path
    if len(path) > 1 and path.endswith("/"):
        path = path.rstrip("/") or "/"
    return path


def _normalize_target(path: str) -> str:
    """Normalise a destination path, preserving a trailing slash for directory routes."""
    raw = path.split("?", 1)[0].split("#", 1)[0].strip()
    if not raw.startswith("/"):
        raw = "/" + raw
    _, rest = _strip_locale(raw)
    if rest != "/" and raw.endswith("/") and not rest.endswith("/"):
        rest += "/"
    return rest


def _strip_locale(path: str) -> tuple[str, str]:
    """Return (locale, locale-free path)."""
    parts = path.split("/")
    if len(parts) > 1 and parts[1] in LOCALES:
        rest = "/" + "/".join(parts[2:])
        return parts[1], rest
    return "", path


def _canonical_key(path: str) -> str:
    """Locale-free, slash-normalised key used in the bundled map."""
    _, rest = _strip_locale(_normalize(path))
    return rest


# --------------------------------------------------------------------------
# Build & Validation
# --------------------------------------------------------------------------

def build_redirect_map(aliases: Iterable[tuple[str, str]]) -> RedirectBuildResult:
    """Compress an alias list into a locale-parametric redirect map.

    ``aliases`` is any iterable of ``(old_path, new_path)`` pairs.
    """
    mapping: dict[str, str] = {}
    collisions: dict[str, str] = {}
    warnings: list[str] = []
    source_rules = 0
    dropped_self = 0
    dropped_slash = 0

    for old, new in aliases:
        source_rules += 1
        old_clean = old.split("?", 1)[0].split("#", 1)[0].strip()
        old_norm = _normalize(old_clean)

        if old_clean.endswith("/") and old_clean != "/":
            dropped_slash += 1

        key = _canonical_key(old_norm)
        target = _normalize_target(new)
        target_key = _canonical_key(target)

        if key == target_key:
            dropped_self += 1
            continue

        if key in mapping and mapping[key] != target:
            collisions.setdefault(key, mapping[key])
            warnings.append(
                f"destination collision for {key!r}: kept {mapping[key]!r}, ignored {target!r}"
            )
            continue

        mapping[key] = target

    # Collapse chains: A -> B -> C becomes A -> C, B -> C.
    collapsed = 0
    for key in list(mapping):
        seen = {key}
        current_target = mapping[key]
        current_key = _canonical_key(current_target)
        while current_key in mapping:
            if current_key in seen:
                raise RedirectError(
                    f"redirect loop detected involving {key!r}: "
                    + " -> ".join(sorted(seen))
                )
            seen.add(current_key)
            current_target = mapping[current_key]
            current_key = _canonical_key(current_target)
        if current_target != mapping[key]:
            collapsed += 1
        mapping[key] = current_target

    # Final invariant: no key may equal its own destination.
    for key, target in list(mapping.items()):
        if key == _canonical_key(target):
            del mapping[key]
            dropped_self += 1

    if collisions:
        warnings.append(f"{len(collisions)} destination collision(s) resolved by first-wins")

    return RedirectBuildResult(
        mapping=dict(sorted(mapping.items())),
        source_rules=source_rules,
        collapsed_loops=collapsed,
        dropped_self=dropped_self,
        dropped_slash_variants=dropped_slash,
        warnings=warnings,
    )


def validate(result: RedirectBuildResult, *, asset_paths: set[str] | None = None) -> list[str]:
    """Return a list of blocking problems. Empty list means safe to deploy."""
    problems: list[str] = []

    for key, target in result.mapping.items():
        tkey = _canonical_key(target)
        if key == tkey:
            problems.append(f"self-redirect: {key}")
        if not target.startswith("/"):
            problems.append(f"non-absolute destination for {key}: {target!r}")
        if tkey in result.mapping:
            problems.append(f"unresolved chain: {key} -> {target} (target is itself a source)")

    if asset_paths is not None:
        for key, target in result.mapping.items():
            clean = target.rstrip("/") or "/"
            candidates = {target, clean, f"{clean}.html", f"{clean}/index.html"}
            if not candidates & asset_paths:
                problems.append(f"destination not found in assets: {key} -> {target}")

    return problems


def bundle_size_bytes(result: RedirectBuildResult) -> int:
    return len(json.dumps(result.mapping, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))


def capacity_report(result: RedirectBuildResult) -> dict[str, object]:
    size = bundle_size_bytes(result)
    ratio = size / WORKER_BUNDLE_LIMIT_BYTES
    return {
        "entries": result.entries,
        "source_rules": result.source_rules,
        "compression_ratio": round(result.compression_ratio, 2),
        "map_bytes": size,
        "bundle_limit_bytes": WORKER_BUNDLE_LIMIT_BYTES,
        "bundle_used_pct": round(ratio * 100, 3),
        "status": (
            "critical" if ratio >= 0.95
            else "warning" if ratio >= 0.85
            else "notice" if ratio >= BUNDLE_WARN_RATIO
            else "ok"
        ),
    }


def write_redirect_map(result: RedirectBuildResult, path: Path | str = DEFAULT_MAP_PATH) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(
        json.dumps(result.mapping, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)
    return path


def generate(
    aliases: Iterable[tuple[str, str]],
    *,
    path: Path | str = DEFAULT_MAP_PATH,
    asset_paths: set[str] | None = None,
) -> RedirectBuildResult:
    """Full pipeline: build -> validate -> write. Raises RedirectError on failure."""
    result = build_redirect_map(aliases)
    problems = validate(result, asset_paths=asset_paths)
    if problems:
        raise RedirectError("redirect map validation failed:\n  " + "\n  ".join(problems))
    write_redirect_map(result, path)
    return result


# --------------------------------------------------------------------------
# Existing NEXDO URL Staging Pipeline (Preserved & Upgraded)
# --------------------------------------------------------------------------

def public_map(site=SITE):
    fixed = json.loads((ROOT / "auto_agent/public-url-map.json").read_text(encoding="utf-8"))
    occupied = {
        "/" + p.parent.relative_to(site).as_posix() + "/"
        for k in ("mobile", "games")
        for p in (site / k / "apps").glob("*/index.html")
    }
    used = set(fixed.values()) | occupied
    mapping = dict(fixed)
    for old in sorted(occupied):
        if old in mapping:
            continue
        m = re.fullmatch(r"/(mobile|games)/apps/(.+)-\d{6,}/", old)
        if not m:
            continue
        kind, name = m.groups()
        suffix = "game" if kind == "games" else "app"
        if re.search(r"(?:^|-)(?:game|games|app|chat|assistant|editor)(?:-|$)", name):
            suffix = ""
        new = f"/{kind}/apps/{name}" + ("-" + suffix if suffix else "") + "/"
        if new in used:
            new = f"/{kind}/apps/{name}-" + ("mobile-game" if kind == "games" else "mobile-download") + "/"
        if new in used:
            print("Collision: keeping source URL", old)
            continue
        used.add(new)
        mapping[old] = new
    result = {}
    for old, new in mapping.items():
        for locale in ("", "/fr", "/ar"):
            a, b = locale + old, locale + new
            if (site / a.strip("/") / "index.html").is_file():
                result[a] = b
    assert len(set(result.values())) == len(result), "Duplicate destination"
    assert not set(result) & set(result.values()), "Redirect cycle"
    return result


def write_search_indexes(mapping):
    from search_index import build

    build(mapping)


def rebuild_canonical_sitemap():
    """Build final apex sitemap from indexable deployed HTML routes."""
    from bs4 import BeautifulSoup
    from urllib.parse import urlsplit
    from incremental_cache import StageCache, script_version, text_sha256

    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    xhtml = "http://www.w3.org/1999/xhtml"
    ET.register_namespace("", ns)
    ET.register_namespace("xhtml", xhtml)
    q = lambda n: "{" + ns + "}" + n
    pages = {}
    aliases = {}
    for file in sorted(SITE.rglob("*.html")):
        rel = file.relative_to(SITE)
        if rel.parts[0] == "assets":
            continue
        if rel.name == "index.html":
            parent = rel.parent.as_posix()
            route = "/" if parent == "." else "/" + parent + "/"
        else:
            route = "/" + rel.as_posix().removesuffix(".html")
        canonical = BASE + route
        if canonical in pages:
            raise RuntimeError("Canonical route collision: " + canonical)
        pages[canonical] = file
        aliases[BASE + "/" + rel.as_posix()] = canonical
        aliases[canonical] = canonical

    def normalize(value):
        return aliases.get(value, value)

    sitemap = SITE / "sitemap.xml"
    previous = ET.parse(sitemap).getroot()
    lastmod = {}
    for node in previous.findall(q("url")):
        loc = node.findtext(q("loc"))
        mod = node.findtext(q("lastmod"))
        if loc and mod:
            lastmod[normalize(loc)] = mod
    indexable = {}
    alias_sig = text_sha256(json.dumps(aliases, ensure_ascii=False, sort_keys=True))
    cache = StageCache("sitemap_index", script_version(Path(__file__), alias_sig))
    valid_keys = set()
    for canonical, file in pages.items():
        if file.name in ("locker.html", "404.html"):
            continue
        rel_key = file.relative_to(SITE).as_posix()
        valid_keys.add(rel_key)
        old = file.read_text(encoding="utf-8")
        in_digest = text_sha256(old)
        hit, cached = cache.match(rel_key, in_digest)
        if hit and isinstance(cached, dict):
            if cached.get("ok"):
                indexable[canonical] = [tuple(pair) for pair in cached.get("alt", [])]
            continue
        soup = BeautifulSoup(old, "html.parser")
        if not soup.head:
            cache.update(rel_key, in_digest, {"ok": False})
            continue
        robots = " ".join(
            tag.get("content", "")
            for tag in soup.head.find_all("meta")
            if tag.get("name", "").lower() in ("robots", "googlebot")
        )
        if re.search(r"\bnoindex\b", robots, re.I):
            cache.update(rel_key, in_digest, {"ok": False})
            continue
        if any(tag.get("http-equiv", "").lower() == "refresh" for tag in soup.head.find_all("meta")):
            cache.update(rel_key, in_digest, {"ok": False})
            continue
        for node in soup.head.find_all("link", rel="canonical"):
            node.decompose()
        soup.head.append(soup.new_tag("link", attrs={"rel": "canonical", "href": canonical}))
        for node in soup.head.find_all("meta", property="og:url"):
            node["content"] = canonical
        for node in soup.head.find_all("link", rel="alternate", hreflang=True):
            if node.get("href"):
                node["href"] = normalize(node["href"])

        def normalize_json(value):
            if isinstance(value, str):
                prefix, sep, fragment = value.partition("#")
                return normalize(prefix) + (sep + fragment if sep else "")
            if isinstance(value, list):
                return [normalize_json(v) for v in value]
            if isinstance(value, dict):
                return {k: normalize_json(v) for k, v in value.items()}
            return value

        for node in soup.head.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(node.string or node.get_text())
            except (TypeError, ValueError):
                continue
            revised = normalize_json(data)
            if revised != data:
                node.string = json.dumps(revised, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        alternates = [
            (node.get("hreflang"), node.get("href"))
            for node in soup.head.find_all("link", rel="alternate", hreflang=True)
        ]
        indexable[canonical] = alternates
        new = str(soup)
        if new != old:
            file.write_text(new, encoding="utf-8")
            out_digest = text_sha256(new)
        else:
            out_digest = in_digest
        cache.update(rel_key, out_digest, {"ok": True, "alt": [list(pair) for pair in alternates]})
    cache.prune(valid_keys)
    cache.save()
    root = ET.Element(q("urlset"))
    for canonical, alternates in indexable.items():
        entry = ET.SubElement(root, q("url"))
        ET.SubElement(entry, q("loc")).text = canonical
        if canonical in lastmod:
            ET.SubElement(entry, q("lastmod")).text = lastmod[canonical]
        seen = set()
        for lang, href in alternates:
            if href in indexable and lang and lang not in seen:
                ET.SubElement(entry, "{" + xhtml + "}link", {"rel": "alternate", "hreflang": lang, "href": href})
                seen.add(lang)
    assert len(indexable) > 750, "Unexpectedly small canonical sitemap"
    assert all(urlsplit(url).hostname == "nexdo.tech" and not url.endswith(".html") for url in indexable)
    ET.ElementTree(root).write(sitemap, encoding="utf-8", xml_declaration=True)
    (SITE / "robots.txt").write_text(
        "User-agent: *\nAllow: /\nSitemap: " + BASE + "/sitemap.xml\n", encoding="utf-8"
    )
    print(
        f"CANONICAL SITEMAP: {len(indexable)} indexable pages; {len(pages)-len(indexable)} excluded; apex only; no HTML redirects",
        flush=True,
    )


def _site_asset_paths(site: Path = SITE) -> set[str]:
    paths: set[str] = set()
    for p in site.rglob("*.html"):
        rel = "/" + p.relative_to(site).as_posix()
        paths.add(rel)
        if rel.endswith("/index.html"):
            base = rel[:-10]
            paths.add(base)
            paths.add(base.rstrip("/") or "/")
        else:
            paths.add(rel.removesuffix(".html"))
    return paths


def _collect_aliases(mapping: dict[str, str], site: Path = SITE) -> list[tuple[str, str]]:
    from canonical_aliases import HTML_ALIASES, permanent_html_aliases

    # Verify the five confirmed HTML sources exist and have unambiguous targets.
    permanent_html_aliases(site)
    aliases = list(mapping.items())
    for alias in HTML_ALIASES:
        aliases.append((alias, alias.removesuffix(".html")))
    return aliases


def stage():
    from migrate_domain import migrate

    migrate()
    mapping = public_map()
    if not mapping:
        raise RuntimeError("No numeric routes found; deploy only from source checkout")

    aliases = _collect_aliases(mapping, SITE)
    redirects_file = SITE / "_redirects"
    if redirects_file.exists():
        raise RuntimeError("Unexpected existing _redirects file; scalable Worker redirect-map.json is used instead")

    # Replace only site-relative or same-origin URL paths, never publisher URLs.
    keys = sorted((p.rstrip("/") for p in mapping), key=len, reverse=True)
    rx = re.compile(
        r"(?<![A-Za-z0-9_./-])(?P<origin>https://nexdo\.tech)?(?P<path>"
        + "|".join(map(re.escape, keys))
        + r")(?P<tail>/index\.html|/)?(?=$|[\s\"'<>?#),;])"
    )

    def rewrite(text):
        return rx.sub(lambda m: (m["origin"] or "") + mapping[m["path"] + "/"], text)

    for p in list(SITE.rglob("*.html")) + [SITE / "sitemap.xml"] + list((SITE / "assets").glob("*.js")):
        if not p.is_file():
            continue
        old = p.read_text(encoding="utf-8")
        new = rewrite(old)
        if old != new:
            p.write_text(new, encoding="utf-8")

    for old, new in mapping.items():
        src = SITE / old.strip("/") / "index.html"
        dst = SITE / new.strip("/") / "index.html"
        if dst.exists():
            raise RuntimeError(f"Destination exists: {dst}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        src.rename(dst)
        if not any(src.parent.iterdir()):
            src.parent.rmdir()
        html_text = dst.read_text(encoding="utf-8")
        if BASE + new not in html_text:
            raise RuntimeError(f"Canonical destination missing: {new}")

    # Generate scalable Worker redirect map (no 2,000-rule `_redirects` ceiling).
    asset_paths = _site_asset_paths(SITE)
    result = generate(aliases, asset_paths=asset_paths)
    report = capacity_report(result)
    print(
        f"SCALABLE REDIRECT MAP: {result.entries} entries (from {result.source_rules} localized rules, "
        f"compression {report['compression_ratio']}x, {report['map_bytes']} bytes, status={report['status']})",
        flush=True,
    )
    if result.warnings:
        for w in result.warnings[:10]:
            print("REDIRECT WARNING:", w, flush=True)

    sitemap_path = SITE / "sitemap.xml"
    ns = "http://www.sitemaps.org/schemas/sitemap/0.9"
    xhtml = "http://www.w3.org/1999/xhtml"
    ET.register_namespace("", ns)
    ET.register_namespace("xhtml", xhtml)
    tree = ET.parse(sitemap_path)
    root = tree.getroot()
    q = lambda n: "{" + ns + "}" + n
    existing = {}
    for entry in list(root.findall(q("url"))):
        loc = entry.find(q("loc"))
        if loc is None or not loc.text:
            continue
        if loc.text in existing:
            root.remove(entry)
        else:
            existing[loc.text] = entry
    for old, new in mapping.items():
        if BASE + old in existing:
            raise RuntimeError("Old sitemap URL " + old)
        if BASE + new not in existing:
            entry = ET.SubElement(root, q("url"))
            ET.SubElement(entry, q("loc")).text = BASE + new
            existing[BASE + new] = entry
        entry = existing[BASE + new]
        unlocalized = re.sub(r"^/(fr|ar)(?=/)", "", new)
        for link in list(entry.findall("{" + xhtml + "}link")):
            entry.remove(link)
        for lang, prefix in [("en", ""), ("fr", "/fr"), ("ar", "/ar"), ("x-default", "")]:
            alt = prefix + unlocalized
            if (SITE / alt.strip("/") / "index.html").is_file():
                ET.SubElement(entry, "{" + xhtml + "}link", {"rel": "alternate", "hreflang": lang, "href": BASE + alt})
    tree.write(sitemap_path, encoding="utf-8", xml_declaration=True)
    rebuild_canonical_sitemap()

    from adsense_compliance import configure_adsense

    configure_adsense()
    write_search_indexes(mapping)
    from first_paint import run as prepare_first_paint

    prepare_first_paint()
    from social_previews import run as prepare_social_previews

    prepare_social_previews(SITE)
    from coverage_audit import stage_coverage_repairs

    stage_coverage_repairs(SITE, mapping)

    try:
        from cf_capacity_audit import audit as cf_audit

        cf_audit(enforce=True)
    except ImportError:
        pass

    print("Sitemap includes every staged localized route:", len(mapping))
    print(f"SEO URL staging complete: {len(mapping)} localized routes; {result.entries} Worker redirect-map entries")
    (ROOT / "public-url-live-check.json").write_text(json.dumps(mapping), encoding="utf-8")


def write_map_from_source():
    """Generate worker/redirect-map.json directly from source checkout without mutating site/."""
    mapping = public_map()
    aliases = _collect_aliases(mapping, SITE)
    result = generate(aliases)
    report = capacity_report(result)
    print(
        f"Wrote {DEFAULT_MAP_PATH}: {result.entries} entries "
        f"(covers {len(mapping) * 2 + 5} route+slash variants, {report['map_bytes']} bytes)"
    )
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(add_help=True)
    ap.add_argument(
        "--write-map-only",
        action="store_true",
        help="Regenerate worker/redirect-map.json from source checkout without staging site/",
    )
    args = ap.parse_args()
    if args.write_map_only:
        write_map_from_source()
    else:
        stage()
