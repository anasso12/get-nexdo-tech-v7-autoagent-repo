import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "auto_agent"))

import first_paint  # noqa: E402
import incremental_cache as ic  # noqa: E402


class TestIncrementalCache(unittest.TestCase):
    def test_stage_cache_hit_miss_version_prune_and_full_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            cdir = Path(tmp) / "cache"
            cache = ic.StageCache("demo", "v1", cache_dir=cdir)
            hit, payload = cache.match("apps/demo/index.html", "abc")
            self.assertFalse(hit)
            self.assertIsNone(payload)
            cache.update("apps/demo/index.html", "abc", {"ok": True})
            cache.update("apps/old/index.html", "old", {"ok": False})
            cache.save()

            warm = ic.StageCache("demo", "v1", cache_dir=cdir)
            hit, payload = warm.match("apps/demo/index.html", "abc")
            self.assertTrue(hit)
            self.assertEqual(payload, {"ok": True})

            miss, _ = warm.match("apps/demo/index.html", "def")
            self.assertFalse(miss)

            warm.prune({"apps/demo/index.html"})
            warm.save()

            pruned = ic.StageCache("demo", "v1", cache_dir=cdir)
            self.assertIn("apps/demo/index.html", pruned.entries)
            self.assertNotIn("apps/old/index.html", pruned.entries)

            bumped = ic.StageCache("demo", "v2", cache_dir=cdir)
            self.assertFalse(bumped.match("apps/demo/index.html", "abc")[0])

            with mock.patch.dict(os.environ, {"NEXDO_FULL_REBUILD": "1"}):
                bypassed = ic.StageCache("demo", "v1", cache_dir=cdir)
                self.assertFalse(bypassed.enabled)
                self.assertFalse(bypassed.match("apps/demo/index.html", "abc")[0])

    def test_first_paint_incremental_cache_preserves_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / "site"
            assets = site / "assets"
            cache_dir = root / ".nexdo-cache"
            assets.mkdir(parents=True)
            for name in ("catalog-search.js", "mobile-nav.js", "nexdo-experience.js", "brand-flip-cards.js"):
                text = "export function mountCatalogSearch(){}" if name == "catalog-search.js" else "console.log('ok');"
                (assets / name).write_text(text, encoding="utf-8")

            sample = site / "index.html"
            sample.write_text(
                "<!doctype html><html lang='en'><head><title>Test</title></head>"
                "<body><header class='header'><nav class='nav'></nav></header><main>ok</main></body></html>",
                encoding="utf-8",
            )

            bs_calls = 0
            real_bs = first_paint.BeautifulSoup

            def tracked_bs(*args, **kwargs):
                nonlocal bs_calls
                bs_calls += 1
                return real_bs(*args, **kwargs)

            with (
                mock.patch.object(first_paint, "SITE", site),
                mock.patch.object(first_paint, "ASSETS", assets),
                mock.patch("incremental_cache.CACHE_DIR", cache_dir),
                mock.patch.object(first_paint, "StageCache", lambda n, v: ic.StageCache(n, v, cache_dir=cache_dir)),
                mock.patch.object(first_paint, "BeautifulSoup", tracked_bs),
            ):
                first_paint.run()
                self.assertEqual(bs_calls, 1)
                rendered = sample.read_text(encoding="utf-8")
                self.assertIn('data-nexdo-critical-ui="1"', rendered)

                # Second run should hit cache cleanly with 0 BeautifulSoup parses and identical HTML.
                first_paint.run()
                self.assertEqual(bs_calls, 1)
                self.assertEqual(sample.read_text(encoding="utf-8"), rendered)


if __name__ == "__main__":
    unittest.main()
