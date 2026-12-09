import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "auto_agent"))
import supervisor

class SupervisorTests(unittest.TestCase):
    def test_deficit_and_missing_binding(self):
        rows = [{"category": "Blog articles", "published": 3, "target": 5, "reasons": {"duplicate": 2}}]
        cap = {"overall_status": "warning", "warnings": ["capacity"]}
        with patch.object(supervisor.quota, "build", return_value=rows), patch.object(supervisor.capacity, "measure", return_value=cap), patch.object(supervisor, "_load_sync_status", return_value={}), patch.object(supervisor.Path, "read_text", return_value="{}"):
            report = supervisor.build()
        self.assertEqual(report["published"], 3)
        self.assertEqual(report["target"], 5)
        self.assertFalse(report["live_deployment_verified"])
        self.assertFalse(report["d1_binding_configured"])
        self.assertEqual(report["d1_binding_status"], "missing")
        self.assertEqual({t["owner"] for t in report["tasks"]}, {"editorial", "d1-migration", "infrastructure"})

    def test_no_deficit(self):
        rows = [{"category": "PC Security", "published": 10, "target": 10, "reasons": {}}]
        with patch.object(supervisor.quota, "build", return_value=rows), patch.object(supervisor.capacity, "measure", return_value={"overall_status": "ok"}), patch.object(supervisor, "_load_sync_status", return_value={}), patch.object(supervisor.Path, "read_text", return_value='{"d1_databases":[{"binding":"DB","database_id":"test"}]}'):
            report = supervisor.build()
        self.assertEqual(report["tasks"], [])
        self.assertTrue(report["d1_binding_configured"])
        self.assertFalse(report["live_deployment_verified"])

    def test_d1_sync_telemetry_and_recovery_tasks(self):
        rows = [{"category": "PC Security", "published": 10, "target": 10, "reasons": {}}]
        sync_ok = {
            "status": "synced",
            "last_successful_sync": "2026-12-09T22:00:00Z",
            "record_counts": {"remote_apps": 4915, "remote_articles": 162, "local_apps": 4915, "local_articles": 162, "missing_apps": 0, "missing_articles": 0},
            "database_size_bytes": 4_500_000,
            "migrations_applied": ["0001_catalog.sql"],
            "daily_usage": {"date": "2026-12-09", "rows_read": 15000, "rows_written": 5077},
            "live_deployment_verified": True,
        }
        with patch.object(supervisor.quota, "build", return_value=rows), patch.object(supervisor.capacity, "measure", return_value={"overall_status": "ok"}), patch.object(supervisor, "_load_sync_status", return_value=sync_ok), patch.object(supervisor.Path, "read_text", return_value='{"d1_databases":[{"binding":"DB","database_id":"test"}],"assets":{"run_worker_first":["/apps/*"]}}'):
            report = supervisor.build()
        self.assertEqual(report["tasks"], [])
        self.assertEqual(report["d1_sync_status"], "synced")
        self.assertEqual(report["d1_record_counts"]["apps"], 4915)
        self.assertTrue(report["migration_readiness"]["ready_for_offload"])
        self.assertFalse(report["migration_readiness"]["offload_enabled"])
        self.assertTrue(report["live_deployment_verified"])

        sync_err = {**sync_ok, "status": "error", "last_error": "D1 timeout", "live_deployment_verified": False}
        with patch.object(supervisor.quota, "build", return_value=rows), patch.object(supervisor.capacity, "measure", return_value={"overall_status": "ok"}), patch.object(supervisor, "_load_sync_status", return_value=sync_err), patch.object(supervisor.Path, "read_text", return_value='{"d1_databases":[{"binding":"DB","database_id":"test"}]}'):
            err_report = supervisor.build()
        self.assertEqual([t["owner"] for t in err_report["tasks"]], ["d1-sync"])
