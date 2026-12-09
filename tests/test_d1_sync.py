import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "auto_agent"))
import d1_sync


SAMPLE_APPS = [
    {
        "slug": f"app-{i}",
        "locale": "en",
        "vertical": "pc",
        "category": "Utilities",
        "canonical_path": f"/apps/app-{i}/",
        "title": f"App {i} | NEXDO",
        "meta_description": "Verified utility.",
        "summary": "Verified summary.",
        "benefits": "Fast.",
        "install_guide": "Install.",
        "limitations": "None.",
        "official_url": "https://example.org/app",
        "logo_url": "/assets/logo.svg",
        "schema_json": "{}",
        "published_date": "2026-12-09",
    }
    for i in range(5)
]

SAMPLE_ARTICLES = [
    {
        "slug": "guide-1",
        "locale": "en",
        "canonical_path": "/blog/guide-1/",
        "title": "Guide 1",
        "meta_description": "Guide desc.",
        "body_html": "<p>Safe body.</p>",
        "cover_light": "/assets/blog-ai-light.svg",
        "cover_dark": "/assets/blog-ai-dark.svg",
        "published_date": "2026-12-09",
    }
]


class D1SyncTests(unittest.TestCase):
    def _make_workspace(self, with_binding: bool = True):
        tmp = tempfile.TemporaryDirectory()
        root = Path(tmp.name)
        state = root / "state"
        site = root / "site"
        state.mkdir()
        site.mkdir()
        wrangler = root / "wrangler.jsonc"
        cfg = {"name": "nexdo"}
        if with_binding:
            cfg["d1_databases"] = [{
                "binding": "DB",
                "database_name": "nexdo-catalog",
                "database_id": "8161d7f1-96de-4770-a583-40c1081200ff",
                "migrations_dir": "worker/migrations",
            }]
        wrangler.write_text(json.dumps(cfg), encoding="utf-8")
        return tmp, root, state, site, wrangler

    def test_pre_merge_skips_cleanly_without_binding(self):
        tmp, root, state, site, wrangler = self._make_workspace(with_binding=False)
        try:
            with patch.object(d1_sync.d1_catalog, "collect_records", return_value=(SAMPLE_APPS, SAMPLE_ARTICLES)), \
                 patch.object(d1_sync.d1_catalog, "audit_export", return_value={"problems": []}):
                res = d1_sync.sync_catalog(mode="incremental", state_dir=state, site_dir=site, wrangler_path=wrangler, lock_path=root / "sync.lock")
            self.assertEqual(res["status"], "pre_merge_pending")
            self.assertEqual(res["pending_app_records"], 5)
            self.assertFalse((state / "d1-sync-checkpoint.json").exists())
        finally:
            tmp.cleanup()

    def test_incremental_checkpoint_persists_per_confirmed_batch(self):
        tmp, root, state, site, wrangler = self._make_workspace(with_binding=True)
        try:
            calls = []

            def fake_runner(cmd):
                calls.append(cmd)
                if "--file" in cmd:
                    return 0, json.dumps([{"success": True, "meta": {"rows_read": 2, "rows_written": 2, "size_after": 65536}}]), ""
                # verify_remote_state queries
                if "sqlite_master" in " ".join(cmd):
                    return 0, json.dumps([
                        {"results": [{"k": "apps_count", "v": 5, "u": 5}, {"k": "articles_count", "v": 1, "u": 1}], "success": True, "meta": {"rows_read": 6, "rows_written": 0}},
                        {"results": [{"locale": "en", "vertical": "pc", "cnt": 5}], "success": True, "meta": {}},
                        {"results": [{"locale": "en", "cnt": 1}], "success": True, "meta": {}},
                        {"results": [{"page_count": 16}], "success": True, "meta": {}},
                        {"results": [{"page_size": 4096}], "success": True, "meta": {}},
                        {"results": [{"name": "d1_migrations"}], "success": True, "meta": {}},
                        {"results": [{"canonical_path": a["canonical_path"]} for a in SAMPLE_APPS], "success": True, "meta": {}},
                        {"results": [{"canonical_path": "/blog/guide-1/"}], "success": True, "meta": {}},
                    ]), ""
                return 0, json.dumps([{"results": [{"name": "0001_catalog.sql"}], "success": True, "meta": {"rows_read": 1, "rows_written": 0}}]), ""

            with patch.object(d1_sync.d1_catalog, "collect_records", return_value=(SAMPLE_APPS, SAMPLE_ARTICLES)), \
                 patch.object(d1_sync.d1_catalog, "audit_export", return_value={"problems": []}):
                res1 = d1_sync.sync_catalog(
                    mode="incremental", batch_size=2, state_dir=state, site_dir=site, wrangler_path=wrangler, lock_path=root / "sync.lock", runner=fake_runner
                )
            self.assertEqual(res1["status"], "synced")
            self.assertEqual(res1["synced_rows_this_run"], 6)
            batch_file_calls = [c for c in calls if "--file" in c]
            self.assertEqual(len(batch_file_calls), 3)  # 6 rows / batch_size=2 = 3 batches

            # Second run with identical digests sends zero batch writes
            calls.clear()
            with patch.object(d1_sync.d1_catalog, "collect_records", return_value=(SAMPLE_APPS, SAMPLE_ARTICLES)), \
                 patch.object(d1_sync.d1_catalog, "audit_export", return_value={"problems": []}):
                res2 = d1_sync.sync_catalog(
                    mode="incremental", batch_size=2, state_dir=state, site_dir=site, wrangler_path=wrangler, lock_path=root / "sync.lock", runner=fake_runner
                )
            self.assertEqual(res2["synced_rows_this_run"], 0)
            self.assertEqual([c for c in calls if "--file" in c], [])
        finally:
            tmp.cleanup()

    def test_transient_retry_and_lock_collision(self):
        attempts = {"n": 0}

        def flaky_runner(_cmd):
            attempts["n"] += 1
            if attempts["n"] < 3:
                return 1, "", "503 Service Unavailable rate limit"
            return 0, "[]", ""

        rc, _, _ = d1_sync._run_with_backoff(["wrangler"], flaky_runner, sleep_fn=lambda _s: None)
        self.assertEqual(rc, 0)
        self.assertEqual(attempts["n"], 3)

        tmp, root, _, _, _ = self._make_workspace()
        try:
            lock_path = root / "sync.lock"
            with d1_sync.SyncLock(lock_path):
                with self.assertRaises(RuntimeError):
                    with d1_sync.SyncLock(lock_path):
                        pass
            self.assertFalse(lock_path.exists())
        finally:
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()
