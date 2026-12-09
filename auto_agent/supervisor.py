#!/usr/bin/env python3
"""Read-only supervisor: reconcile quota, capacity, D1 catalog health, and migration readiness."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
import daily_quota_audit as quota
import cf_capacity_audit as capacity

ROOT = Path(__file__).resolve().parents[1]
D1_READ_LIMIT = 5_000_000
D1_WRITE_LIMIT = 100_000
D1_SIZE_LIMIT_BYTES = 500 * 1024 * 1024


def _load_sync_status(root: Path = ROOT) -> dict:
    path = root / "auto_agent" / "state" / "d1-sync-status.json"
    if not path.is_file():
        return {}
    try:
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def build():
    rows = quota.build()
    cap = capacity.measure()
    cfg = json.loads((ROOT / "wrangler.jsonc").read_text())
    binding = any(x.get("binding") == "DB" and x.get("database_id") for x in cfg.get("d1_databases", []))
    rwf = (cfg.get("assets") or {}).get("run_worker_first") or []
    rwf_count = len(rwf) if isinstance(rwf, list) else (1 if rwf else 0)

    sync = _load_sync_status(ROOT)
    sync_state = str(sync.get("status") or ("not_initialized"))
    counts = sync.get("record_counts") if isinstance(sync.get("record_counts"), dict) else {}
    remote_details = sync.get("remote_details") if isinstance(sync.get("remote_details"), dict) else {}
    usage = sync.get("daily_usage") if isinstance(sync.get("daily_usage"), dict) else {}
    rows_read = int(usage.get("rows_read") or 0)
    rows_written = int(usage.get("rows_written") or 0)
    db_size_bytes = int(sync.get("database_size_bytes") or 0)
    missing_apps = int(counts.get("missing_apps") or 0)
    missing_articles = int(counts.get("missing_articles") or 0)
    migrations = sync.get("migrations_applied") if isinstance(sync.get("migrations_applied"), list) else []

    reads_rem = max(0, D1_READ_LIMIT - rows_read)
    writes_rem = max(0, D1_WRITE_LIMIT - rows_written)
    size_rem = max(0, D1_SIZE_LIMIT_BYTES - db_size_bytes)
    free_limits = cap.get("free_runtime_limits") or {}

    tasks = []
    for row in rows:
        missing = max(0, row["target"] - row["published"])
        if missing:
            tasks.append({"owner": "editorial" if row["category"] == "Blog articles" else "publishing", "category": row["category"], "missing": missing, "status": "PENDING", "reasons": row["reasons"]})
    if not binding:
        tasks.append({"owner": "d1-migration", "status": "BLOCKED", "reason": "Production DB binding absent in repository configuration; verify account and provision authorized database before offloading."})
    if cap["overall_status"] != "ok":
        tasks.append({"owner": "infrastructure", "status": "PENDING", "reasons": cap["warnings"]})
    if sync_state == "error":
        tasks.append({"owner": "d1-sync", "status": "PENDING", "reason": sync.get("last_error") or "D1 synchronization failed"})
    elif binding and (sync_state == "incomplete" or missing_apps > 0 or missing_articles > 0):
        tasks.append({"owner": "d1-sync", "status": "PENDING", "missing_apps": missing_apps, "missing_articles": missing_articles, "reason": "D1 database missing local catalog records"})
    if rows_written / D1_WRITE_LIMIT >= 0.70 or db_size_bytes / D1_SIZE_LIMIT_BYTES >= 0.70:
        tasks.append({"owner": "infrastructure", "status": "PENDING", "reason": "D1 Free plan capacity threshold (>=70%) reached"})

    live_verified = bool(sync.get("live_deployment_verified", False))
    ready_for_offload = bool(binding and sync_state == "synced" and missing_apps == 0 and missing_articles == 0 and migrations)

    return {
        "date": quota.DAY,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "published": sum(r["published"] for r in rows),
        "target": sum(r["target"] for r in rows),
        "rows": rows,
        "capacity": cap,
        "d1_binding_configured": binding,
        "d1_binding_status": "configured" if binding else "missing",
        "d1_record_counts": {
            "apps": int(counts.get("remote_apps") or 0),
            "articles": int(counts.get("remote_articles") or 0),
            "local_apps": int(counts.get("local_apps") or 0),
            "local_articles": int(counts.get("local_articles") or 0),
        },
        "d1_sync_status": sync_state,
        "d1_last_successful_sync": sync.get("last_successful_sync"),
        "d1_missing_records": {
            "apps": missing_apps,
            "articles": missing_articles,
            "sample": remote_details.get("missing_sample", []),
        },
        "d1_database_size_bytes": db_size_bytes,
        "d1_database_size_mb": round(db_size_bytes / (1024 * 1024), 3),
        "d1_daily_usage": {
            "date": usage.get("date") or quota.DAY,
            "rows_read": rows_read,
            "rows_written": rows_written,
        },
        "worker_limits_and_usage": {
            "worker_requests_limit_per_day": int(free_limits.get("worker_requests_per_day") or 100_000),
            "worker_cpu_ms_limit": int(free_limits.get("worker_cpu_ms") or 10),
            "selective_routing_patterns": rwf_count,
            "selective_routing_limit": 100,
        },
        "d1_remaining_free_capacity": {
            "reads_remaining": reads_rem,
            "reads_remaining_pct": round(reads_rem / D1_READ_LIMIT * 100, 2),
            "writes_remaining": writes_rem,
            "writes_remaining_pct": round(writes_rem / D1_WRITE_LIMIT * 100, 2),
            "storage_remaining_bytes": size_rem,
            "storage_remaining_pct": round(size_rem / D1_SIZE_LIMIT_BYTES * 100, 2),
        },
        "migration_readiness": {
            "schema_present": (ROOT / "worker" / "migrations" / "0001_catalog.sql").is_file(),
            "migrations_applied": migrations,
            "selective_routing_patterns": rwf_count,
            "ready_for_offload": ready_for_offload,
            "offload_enabled": False,
        },
        "live_deployment_verified": live_verified,
        "tasks": tasks,
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = build()
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(payload + "\n", encoding="utf-8")
    print(payload)

if __name__ == "__main__":
    main()
