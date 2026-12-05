import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "auto_agent"))

import public_urls  # noqa: E402


class TestPublicUrls(unittest.TestCase):
    def test_existing_functions_preserved(self):
        for name in ("public_map", "write_search_indexes", "rebuild_canonical_sitemap", "stage"):
            self.assertTrue(callable(getattr(public_urls, name, None)), f"Missing {name}")

    def test_exceeds_2000_static_rules_via_locale_compression(self):
        mapping = public_urls.public_map()
        aliases = public_urls._collect_aliases(mapping, public_urls.SITE)
        # Expanded rules under old `_redirects` format would exceed 2,000
        old_rule_count = len(mapping) * 2 + 5
        self.assertGreater(old_rule_count, 2000)

        result = public_urls.build_redirect_map(aliases)
        self.assertEqual(public_urls.validate(result), [])
        self.assertLess(result.entries, 600)
        self.assertGreater(result.compression_ratio, 2.0)

        report = public_urls.capacity_report(result)
        self.assertEqual(report["status"], "ok")
        self.assertLess(report["bundle_used_pct"], 1.0)

    def test_chain_collapsing_and_loop_rejection(self):
        res = public_urls.build_redirect_map([
            ("/apps/a-1/", "/apps/a-2/"),
            ("/apps/a-2/", "/apps/a-final/"),
            ("/fr/apps/a-1/", "/fr/apps/a-2/"),
            ("/apps/self/", "/apps/self/"),
        ])
        self.assertEqual(res.mapping["/apps/a-1"], "/apps/a-final/")
        self.assertEqual(res.mapping["/apps/a-2"], "/apps/a-final/")
        self.assertNotIn("/apps/self", res.mapping)
        self.assertEqual(res.collapsed_loops, 1)
        self.assertEqual(public_urls.validate(res), [])

        with self.assertRaises(public_urls.RedirectError):
            public_urls.build_redirect_map([
                ("/apps/x/", "/apps/y/"),
                ("/apps/y/", "/apps/x/"),
            ])

    def test_collision_first_wins_and_atomic_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "redirect-map.json"
            res = public_urls.generate([
                ("/apps/dup/", "/apps/first/"),
                ("/apps/dup/", "/apps/second/"),
            ], path=out)
            self.assertEqual(res.mapping["/apps/dup"], "/apps/first/")
            self.assertTrue(any("collision" in w for w in res.warnings))
            loaded = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(loaded, {"/apps/dup": "/apps/first/"})


if __name__ == "__main__":
    unittest.main()
