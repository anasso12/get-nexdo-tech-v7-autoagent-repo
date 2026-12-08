#!/usr/bin/env python3
"""Read-only supervisor: reconcile quota, capacity and migration readiness."""
import json
import argparse
from pathlib import Path
from datetime import datetime, timezone
import daily_quota_audit as quota
import cf_capacity_audit as capacity

ROOT = Path(__file__).resolve().parents[1]

def build():
    rows = quota.build()
    cap = capacity.measure()
    cfg = json.loads((ROOT / "wrangler.jsonc").read_text())
    binding = any(x.get("binding") == "DB" and x.get("database_id") for x in cfg.get("d1_databases", []))
    tasks = []
    for row in rows:
        missing = max(0, row["target"] - row["published"])
        if missing:
            tasks.append({"owner": "editorial" if row["category"] == "Blog articles" else "publishing", "category": row["category"], "missing": missing, "status": "PENDING", "reasons": row["reasons"]})
    if not binding:
        tasks.append({"owner": "d1-migration", "status": "BLOCKED", "reason": "Production DB binding absent in repository configuration; verify account and provision authorized database before offloading."})
    if cap["overall_status"] != "ok":
        tasks.append({"owner": "infrastructure", "status": "PENDING", "reasons": cap["warnings"]})
    return {"date": quota.DAY, "generated_at": datetime.now(timezone.utc).isoformat(), "published": sum(r["published"] for r in rows), "target": sum(r["target"] for r in rows), "rows": rows, "capacity": cap, "d1_binding_configured": binding, "live_deployment_verified": False, "tasks": tasks}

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
