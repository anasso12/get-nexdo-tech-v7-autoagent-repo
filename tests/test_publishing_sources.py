import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "auto_agent"))

import agent  # noqa: E402
import source_discovery  # noqa: E402


class TestPublishingSources(unittest.TestCase):
    def test_provider_failover_continues_after_error(self):
        def failing():
            raise RuntimeError("upstream 503")

        def working():
            return [{"slug": "keepassxc", "category": "Security"}]

        self.assertEqual(source_discovery.run("FailingSource", failing), [])
        self.assertEqual(len(source_discovery.run("WorkingSource", working)), 1)

    def test_category_classification_for_security_and_utilities(self):
        self.assertEqual(
            agent.category({"description": "Cross-platform password manager and encryption vault", "topics": []}),
            "Security",
        )
        self.assertEqual(
            agent.category({"description": "Fast incremental backup and file sync utility", "topics": []}),
            "Utilities",
        )

    def test_exhausted_queue_auto_refills_and_skips_failed_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "2026-12-04.json"
            state.write_text(
                json.dumps({
                    "date": "2026-12-04",
                    "queue": [
                        {"slug": "bad-sec-app", "category": "Security", "score": 90},
                    ],
                    "published": [],
                    "failures": {"bad-sec-app": "No verified app logo"},
                    "attempts": {"bad-sec-app": 3},
                }),
                encoding="utf-8",
            )
            doc = json.loads(state.read_text(encoding="utf-8"))
            already = set(doc["published"])
            totals = {cat: 0 for cat in agent.CATS}
            self.assertFalse(
                agent._eligible(doc["queue"][0], already, totals, doc["failures"], doc["attempts"])
            )

            refilled = [{"slug": "good-sec-app", "category": "Security", "score": 80}]
            with mock.patch.object(agent, "discover", return_value=(refilled, {"rss_items": 1, "checked_on": "2026-12-04", "source": "test"})):
                new_doc, count = agent._merge_discovery(state, "2026-12-04")
                self.assertEqual(count, 1)
                slugs = {x["slug"] for x in new_doc["queue"]}
                self.assertIn("good-sec-app", slugs)

    def test_deterministic_sparse_readme_does_not_repeat(self):
        c = {"slug": "sparse-prod", "category": "Productivity", "score": 80}
        self.assertFalse(
            agent._eligible(
                c,
                already=set(),
                totals={"Productivity": 8},
                failed={"sparse-prod": "Publisher README too sparse for useful page"},
                attempts={"sparse-prod": 1},
            )
        )


if __name__ == "__main__":
    unittest.main()
