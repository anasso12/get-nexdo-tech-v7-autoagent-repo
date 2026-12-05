import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "auto_agent"))

import cf_capacity_audit as cf  # noqa: E402


class TestCfCapacityAudit(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(cf.classify(0.69), "ok")
        self.assertEqual(cf.classify(0.70), "notice")
        self.assertEqual(cf.classify(0.849), "notice")
        self.assertEqual(cf.classify(0.85), "warning")
        self.assertEqual(cf.classify(0.949), "warning")
        self.assertEqual(cf.classify(0.95), "critical")

    def test_repo_within_free_limits(self):
        report = cf.measure(ROOT)
        self.assertEqual(report["overall_status"], "ok")
        self.assertFalse(report["wildcard_worker_first"])
        self.assertEqual(report["metrics"]["redirects_static_rules"]["used"], 0)
        self.assertGreater(report["redirect_map_entries"], 350)

    def test_wildcard_run_worker_first_is_critical(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "site").mkdir()
            (root / "worker").mkdir()
            (root / "wrangler.jsonc").write_text(
                json.dumps({"name": "nexdo", "assets": {"run_worker_first": ["/*"]}}),
                encoding="utf-8",
            )
            report = cf.measure(root)
            self.assertTrue(report["wildcard_worker_first"])
            self.assertEqual(report["overall_status"], "critical")
            with self.assertRaises(RuntimeError):
                cf.audit(enforce=True, root=root)


if __name__ == "__main__":
    unittest.main()
