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
        self.assertEqual(cf.LIMITS["worker_bundle_bytes"], 64 * 1024 * 1024)
        self.assertEqual(cf.LIMITS["max_asset_file_bytes"], 25 * 1024 * 1024)
        self.assertEqual(cf.LIMITS["r2_storage_bytes"], 10 * 1024 * 1024 * 1024)
        self.assertIn("projected_staged_asset_files", report["metrics"])
        self.assertGreaterEqual(
            report["metrics"]["projected_staged_asset_files"]["used"],
            report["metrics"]["static_asset_files"]["used"],
        )

    def test_projected_staged_assets_threshold_notice(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "site"
            (site / "apps").mkdir(parents=True)
            (root / "worker").mkdir()
            (root / "wrangler.jsonc").write_text(json.dumps({"name": "nexdo"}), encoding="utf-8")
            # 7,100 HTML pages -> ~14,190 projected staged assets (>=70% of 20,000) when social previews are absent.
            for i in range(7100):
                (site / "apps" / f"p{i}.html").write_text("<html></html>", encoding="utf-8")
            report = cf.measure(root)
            self.assertEqual(report["metrics"]["static_asset_files"]["status"], "ok")
            self.assertEqual(report["metrics"]["projected_staged_asset_files"]["status"], "notice")
            self.assertEqual(report["overall_status"], "notice")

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
