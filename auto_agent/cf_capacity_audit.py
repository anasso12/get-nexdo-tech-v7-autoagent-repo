#!/usr/bin/env python3
"""Audit actual Cloudflare Workers Free resource consumption and capacity thresholds."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
WORKER_DIR = ROOT / "worker"
WRANGLER_PATH = ROOT / "wrangler.jsonc"

# Verified Cloudflare Workers Free limits (official developers.cloudflare.com docs, verified 2026-12-06)
LIMITS = {
    "static_asset_files": 20_000,
    "max_asset_file_bytes": 25 * 1024 * 1024,  # 25 MiB per static asset file
    "worker_bundle_bytes": 64 * 1024 * 1024,  # 64 MiB uncompressed (3/10 MiB compressed limits retired)
    "redirects_static_rules": 2_000,
    "redirects_dynamic_rules": 100,
    "run_worker_first_patterns": 100,
    "worker_requests_per_day": 100_000,
    "worker_cpu_ms": 10,
    "worker_external_subrequests": 50,
    "worker_memory_bytes": 128 * 1024 * 1024,  # 128 MB isolate memory
    "kv_storage_bytes": 1024 * 1024 * 1024,  # 1 GB
    "d1_storage_bytes": 5 * 1024 * 1024 * 1024,  # 5 GB
    "r2_storage_bytes": 10 * 1024 * 1024 * 1024,  # 10 GB Free tier
    "cron_triggers": 5,
}

THRESHOLDS = (
    (0.95, "critical"),
    (0.85, "warning"),
    (0.70, "notice"),
)


def classify(ratio: float) -> str:
    for limit, label in THRESHOLDS:
        if ratio >= limit:
            return label
    return "ok"


def measure(root: Path = ROOT) -> dict[str, object]:
    site = root / "site"
    worker_dir = root / "worker"
    wrangler_path = root / "wrangler.jsonc"

    all_files = [p for p in site.rglob("*") if p.is_file()] if site.exists() else []
    asset_files = len(all_files)
    largest_asset_bytes = max((p.stat().st_size for p in all_files), default=0)
    html_files = sum(1 for p in all_files if p.suffix.lower() == ".html" and "assets" not in p.relative_to(site).parts)
    social_dir = site / "assets" / "social-previews"
    social_preview_files = sum(1 for p in social_dir.glob("*") if p.is_file()) if social_dir.is_dir() else 0
    # During staged deploy, social_previews adds ~1 JPEG card per public HTML page unless compacted/offloaded.
    projected_staged_assets = asset_files if social_preview_files > 0 else asset_files + max(0, html_files - 10)

    redirects_file = site / "_redirects"
    static_redirect_rules = 0
    if redirects_file.is_file():
        static_redirect_rules = sum(
            1
            for line in redirects_file.read_text(encoding="utf-8", errors="replace").splitlines()
            if line.strip() and not line.strip().startswith("#")
        )

    worker_entry = worker_dir / "redirects.mjs"
    redirect_map_file = worker_dir / "redirect-map.json"
    bundle_bytes = 0
    for f in (worker_entry, redirect_map_file):
        if f.is_file():
            bundle_bytes += f.stat().st_size

    redirect_entries = 0
    if redirect_map_file.is_file():
        try:
            redirect_entries = len(json.loads(redirect_map_file.read_text(encoding="utf-8")))
        except (ValueError, OSError):
            redirect_entries = 0

    run_worker_first_count = 0
    wildcard_worker_first = False
    cron_count = 0
    if wrangler_path.is_file():
        cfg = json.loads(wrangler_path.read_text(encoding="utf-8"))
        rwf = cfg.get("assets", {}).get("run_worker_first", [])
        if rwf is True or (isinstance(rwf, list) and "/*" in rwf):
            wildcard_worker_first = True
        run_worker_first_count = len(rwf) if isinstance(rwf, list) else (1 if rwf else 0)
        cron_count = len((cfg.get("triggers") or {}).get("crons") or [])

    metrics = {
        "static_asset_files": {
            "used": asset_files,
            "limit": LIMITS["static_asset_files"],
            "pct": round(asset_files / LIMITS["static_asset_files"] * 100, 2),
            "status": classify(asset_files / LIMITS["static_asset_files"]),
        },
        "projected_staged_asset_files": {
            "used": projected_staged_assets,
            "limit": LIMITS["static_asset_files"],
            "pct": round(projected_staged_assets / LIMITS["static_asset_files"] * 100, 2),
            "status": classify(projected_staged_assets / LIMITS["static_asset_files"]),
        },
        "max_asset_file_bytes": {
            "used": largest_asset_bytes,
            "limit": LIMITS["max_asset_file_bytes"],
            "pct": round(largest_asset_bytes / LIMITS["max_asset_file_bytes"] * 100, 4),
            "status": classify(largest_asset_bytes / LIMITS["max_asset_file_bytes"]),
        },
        "worker_bundle_bytes": {
            "used": bundle_bytes,
            "limit": LIMITS["worker_bundle_bytes"],
            "pct": round(bundle_bytes / LIMITS["worker_bundle_bytes"] * 100, 4),
            "status": classify(bundle_bytes / LIMITS["worker_bundle_bytes"]),
        },
        "redirects_static_rules": {
            "used": static_redirect_rules,
            "limit": LIMITS["redirects_static_rules"],
            "pct": round(static_redirect_rules / LIMITS["redirects_static_rules"] * 100, 2),
            "status": classify(static_redirect_rules / LIMITS["redirects_static_rules"]),
        },
        "run_worker_first_patterns": {
            "used": run_worker_first_count,
            "limit": LIMITS["run_worker_first_patterns"],
            "pct": round(run_worker_first_count / LIMITS["run_worker_first_patterns"] * 100, 2),
            "status": classify(run_worker_first_count / LIMITS["run_worker_first_patterns"]),
        },
        "cron_triggers": {
            "used": cron_count,
            "limit": LIMITS["cron_triggers"],
            "pct": round(cron_count / LIMITS["cron_triggers"] * 100, 2),
            "status": classify(cron_count / LIMITS["cron_triggers"]),
        },
    }

    # Account for both HTML files (145 x 3 = 435/day) and per-page social preview JPEGs (+435/day) unless compacted.
    daily_html_growth = 145 * 3 * (2 if social_preview_files > 0 or projected_staged_assets > asset_files else 1)
    effective_assets = max(asset_files, projected_staged_assets)
    remaining_assets = max(0, LIMITS["static_asset_files"] - effective_assets)
    days_to_asset_limit = round(remaining_assets / daily_html_growth, 1)

    statuses = [m["status"] for m in metrics.values()]
    overall = (
        "critical" if "critical" in statuses
        else "warning" if "warning" in statuses
        else "notice" if "notice" in statuses
        else "ok"
    )

    warnings = []
    if wildcard_worker_first:
        warnings.append("CRITICAL: run_worker_first includes wildcard /*; static assets incur Worker requests")
        overall = "critical"
    for name, m in metrics.items():
        if m["status"] != "ok":
            warnings.append(f"{m['status'].upper()}: {name} at {m['pct']}% ({m['used']}/{m['limit']})")

    return {
        "plan": "Cloudflare Workers Free",
        "overall_status": overall,
        "redirect_map_entries": redirect_entries,
        "social_preview_files": social_preview_files,
        "wildcard_worker_first": wildcard_worker_first,
        "daily_projected_asset_growth": daily_html_growth,
        "estimated_days_to_static_asset_limit": days_to_asset_limit,
        "metrics": metrics,
        "free_runtime_limits": {
            "worker_requests_per_day": LIMITS["worker_requests_per_day"],
            "worker_cpu_ms": LIMITS["worker_cpu_ms"],
            "worker_external_subrequests": LIMITS["worker_external_subrequests"],
            "worker_memory_bytes": LIMITS["worker_memory_bytes"],
            "kv_storage_bytes": LIMITS["kv_storage_bytes"],
            "d1_storage_bytes": LIMITS["d1_storage_bytes"],
            "r2_storage_bytes": LIMITS["r2_storage_bytes"],
            "static_asset_delivery": "direct_from_edge" if not wildcard_worker_first else "worker_first",
        },
        "warnings": warnings,
    }


def audit(*, enforce: bool = False, output_json: str | None = None, root: Path = ROOT) -> dict[str, object]:
    report = measure(root)
    if output_json:
        Path(output_json).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    m = report["metrics"]
    print(
        f"CF CAPACITY [{report['overall_status'].upper()}]: "
        f"assets={m['static_asset_files']['used']}/{m['static_asset_files']['limit']} ({m['static_asset_files']['pct']}%), "
        f"bundle={m['worker_bundle_bytes']['used']}B/{m['worker_bundle_bytes']['limit']}B ({m['worker_bundle_bytes']['pct']}%), "
        f"_redirects={m['redirects_static_rules']['used']}/{m['redirects_static_rules']['limit']}, "
        f"run_worker_first={m['run_worker_first_patterns']['used']}/{m['run_worker_first_patterns']['limit']}, "
        f"runway={report['estimated_days_to_static_asset_limit']}d",
        flush=True,
    )
    for w in report["warnings"]:
        print("CAPACITY ALERT:", w, file=sys.stderr, flush=True)

    if enforce and report["overall_status"] == "critical":
        raise RuntimeError("Cloudflare Free capacity critical (>=95% or unsafe wildcard routing); publishing blocked")
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--enforce", action="store_true", help="Exit non-zero at >=95%% capacity")
    ap.add_argument("--json", dest="output_json", help="Optional path to write JSON report")
    args = ap.parse_args()
    try:
        audit(enforce=args.enforce, output_json=args.output_json)
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
