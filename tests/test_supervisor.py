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
        with patch.object(supervisor.quota, "build", return_value=rows), patch.object(supervisor.capacity, "measure", return_value=cap), patch.object(supervisor.Path, "read_text", return_value="{}"):
            report = supervisor.build()
        self.assertEqual(report["published"], 3)
        self.assertEqual(report["target"], 5)
        self.assertFalse(report["live_deployment_verified"])
        self.assertFalse(report["d1_binding_configured"])
        self.assertEqual({t["owner"] for t in report["tasks"]}, {"editorial", "d1-migration", "infrastructure"})

    def test_no_deficit(self):
        rows = [{"category": "PC Security", "published": 10, "target": 10, "reasons": {}}]
        with patch.object(supervisor.quota, "build", return_value=rows), patch.object(supervisor.capacity, "measure", return_value={"overall_status": "ok"}), patch.object(supervisor.Path, "read_text", return_value='{"d1_databases":[{"binding":"DB","database_id":"test"}]}'):
            report = supervisor.build()
        self.assertEqual(report["tasks"], [])
        self.assertTrue(report["d1_binding_configured"])
        self.assertFalse(report["live_deployment_verified"])
