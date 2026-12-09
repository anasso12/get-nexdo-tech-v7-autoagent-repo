import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "auto_agent"))

import d1_catalog  # noqa: E402


class TestD1Catalog(unittest.TestCase):
    def test_collect_and_verify_sqlite_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            state_dir = tmp_path / "state"
            site_dir = tmp_path / "site"
            state_dir.mkdir(parents=True)
            for rel in (
                "apps/sample-app",
                "fr/apps/sample-app",
                "ar/apps/sample-app",
                "blog/sample-article-2026-12-07",
                "fr/blog/sample-article-2026-12-07",
                "ar/blog/sample-article-2026-12-07",
            ):
                (site_dir / rel).mkdir(parents=True)
                (site_dir / rel / "index.html").write_text("<html><body><time datetime='2026-11-20'></time></body></html>", encoding="utf-8")
            (site_dir / "assets").mkdir(parents=True)
            (site_dir / "assets" / "blog-ai-light.svg").write_text("<svg/>", encoding="utf-8")
            (site_dir / "assets" / "blog-ai-dark.svg").write_text("<svg/>", encoding="utf-8")

            (state_dir / "published.json").write_text(
                json.dumps(
                    [
                        {
                            "slug": "sample-app",
                            "name": "Sample App",
                            "category": "Productivity",
                            "selected_date": "2026-11-20",
                            "release_url": "https://example.org/releases",
                            "logo_url": "https://example.org/logo.png",
                            "copy": {
                                "en": {
                                    "title": "Sample App Download | NEXDO",
                                    "meta_description": "Official download guide for Sample App.",
                                    "summary": "Summary EN.",
                                    "benefits": "Benefits EN.",
                                    "install": "Install EN.",
                                    "limitations": "Limits EN.",
                                },
                                "fr": {
                                    "title": "Sample App Télécharger | NEXDO",
                                    "meta_description": "Guide officiel Sample App.",
                                    "summary": "Résumé FR.",
                                    "benefits": "Avantages FR.",
                                    "install": "Installation FR.",
                                    "limitations": "Limites FR.",
                                },
                                "ar": {
                                    "title": "تنزيل Sample App | NEXDO",
                                    "meta_description": "دليل تنزيل Sample App.",
                                    "summary": "ملخص بالعربية.",
                                    "benefits": "فوائد بالعربية.",
                                    "install": "تثبيت بالعربية.",
                                    "limitations": "ملاحظات بالعربية.",
                                },
                            },
                        }
                    ]
                ),
                encoding="utf-8",
            )
            (state_dir / "blog-published.json").write_text(
                json.dumps(
                    [
                        {"slug": "seed-guide", "seed": True, "copy": {}},
                        {
                            "slug": "sample-article-2026-12-07",
                            "date": "2026-12-07",
                            "art": "ai",
                            "copy": {
                                loc: {
                                    "title": f"Article {loc}",
                                    "description": f"Desc {loc}",
                                    "intro": f"Intro {loc}",
                                    "sections": [{"heading": "H1", "body": "Body text"}],
                                    "conclusion": f"End {loc}",
                                }
                                for loc in ("en", "fr", "ar")
                            },
                        },
                    ]
                ),
                encoding="utf-8",
            )

            apps, articles = d1_catalog.collect_records(state_dir=state_dir, site_dir=site_dir)
            self.assertEqual(len(apps), 3)
            self.assertEqual(len(articles), 3)

            sql_text = d1_catalog.render_sql(apps, articles)
            conn = sqlite3.connect(":memory:")
            conn.executescript((ROOT / "worker" / "migrations" / "0001_catalog.sql").read_text(encoding="utf-8"))
            conn.executescript(sql_text)
            # Re-executing must stay idempotent via ON CONFLICT DO UPDATE
            conn.executescript(sql_text)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM apps").fetchone()[0], 3)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0], 3)
            ar_row = conn.execute("SELECT canonical_path, summary FROM apps WHERE locale='ar'").fetchone()
            self.assertEqual(ar_row[0], "/ar/apps/sample-app/")
            self.assertEqual(ar_row[1], "ملخص بالعربية.")
            conn.close()

            plan = d1_catalog.plan_static_offload(apps, keep_days=7, site_dir=site_dir)
            self.assertGreaterEqual(plan["offloadable_static_pages"], 1)
            audit = d1_catalog.audit_export(apps, articles, site_dir=site_dir)
            self.assertEqual(audit["problems"], [])
            self.assertTrue(audit["apps_reconciled"])
            self.assertTrue(audit["articles_reconciled"])

    def test_audit_detects_unsafe_url_and_html_escaping(self):
        with tempfile.TemporaryDirectory() as tmp:
            site_dir = Path(tmp) / "site"
            (site_dir / "apps" / "bad-app").mkdir(parents=True)
            (site_dir / "apps" / "bad-app" / "index.html").write_text("<html></html>", encoding="utf-8")
            bad_app = {
                "slug": "bad-app",
                "locale": "en",
                "vertical": "pc",
                "category": "Utilities",
                "canonical_path": "/apps/bad-app/",
                "title": "Bad",
                "meta_description": "Desc",
                "summary": "<script>alert(1)</script>",
                "benefits": "",
                "install_guide": "",
                "limitations": "",
                "official_url": "http://insecure.example.com",
                "logo_url": "",
                "schema_json": "{}",
                "published_date": "2026-12-09",
            }
            audit = d1_catalog.audit_export([bad_app], [], site_dir=site_dir)
            joined = " | ".join(audit["problems"])
            self.assertIn("Missing/invalid official HTTPS url", joined)
            self.assertIn("Unsafe script tag", joined)
            self.assertEqual(d1_catalog._esc("<script>"), "&lt;script&gt;")

    def test_full_repo_sqlite_export_is_valid(self):
        apps, articles = d1_catalog.collect_records()
        self.assertGreater(len(apps), 3000)
        self.assertGreater(len(articles), 15)
        a_cnt, b_cnt = d1_catalog.verify_sqlite(d1_catalog.render_sql(apps, articles))
        self.assertEqual(a_cnt, len(apps))
        self.assertEqual(b_cnt, len(articles))


if __name__ == "__main__":
    unittest.main()
