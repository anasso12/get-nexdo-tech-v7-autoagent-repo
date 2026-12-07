import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "auto_agent"))

import blog_agent  # noqa: E402


class TestBlogAgent(unittest.TestCase):
    def test_choose_rotates_cohort_and_excludes_used_ids(self):
        fake_pool = [
            {
                "id": f"tool-{i}",
                "name": f"Tool {i}",
                "description": f"Verified open tool number {i} for workflows.",
                "source": f"https://example.org/tool-{i}",
                "path": f"/mcp/apps/tool-{i}/",
                "platform": "Cross-platform",
                "date": f"2026-12-0{(i % 7) + 1}",
                "stars": 1000 - i * 10,
            }
            for i in range(12)
        ]
        with mock.patch.object(blog_agent, "pool", return_value=fake_pool):
            first = blog_agent.choose("mcp", [], [])
            second = blog_agent.choose("mcp", [], [], exclude_ids={t["id"] for t in first[:3]}, offset=3)
            self.assertEqual(len(first), 5)
            self.assertEqual(len(second), 5)
            self.assertNotEqual([t["id"] for t in first], [t["id"] for t in second])

    def test_generate_includes_avoid_titles_on_retry(self):
        fake_pool = [
            {
                "id": f"mcp-{i}",
                "name": f"MCP Server {i}",
                "description": f"Model Context Protocol utility {i} with documentation.",
                "source": f"https://example.org/mcp-{i}",
                "path": f"/mcp/apps/mcp-{i}/",
                "platform": "Cross-platform",
                "date": "2026-12-07",
                "stars": 500 - i,
            }
            for i in range(6)
        ]
        long_body = " ".join(["Verified server workflow evaluation notes covering installation compatibility and constraints."] * 10)
        gemini_payload = {
            lang: {
                "title": f"Fresh Guide {lang.upper()} on MCP Integration",
                "description": "Concise verified comparison across MCP infrastructure servers.",
                "keyword": "mcp workflow integration",
                "intro": "Practical comparison intro.",
                "sections": [{"heading": f"Section {s}", "body": long_body} for s in range(5)],
                "conclusion": "Verify checksums before installation.",
                "hero_alt": "Editorial illustration for MCP",
                "mid_alt": "Comparison diagram of MCP tools",
            }
            for lang in ("en", "fr", "ar")
        }
        seen_prompts = []

        def fake_gemini(prompt, max_tokens=10500):
            seen_prompts.append(prompt)
            return gemini_payload

        with (
            mock.patch.object(blog_agent, "pool", return_value=fake_pool),
            mock.patch.object(blog_agent, "gemini", side_effect=fake_gemini),
        ):
            entry = blog_agent.generate(
                "mcp",
                [],
                [],
                avoid_titles=["Old Duplicate Title"],
                prior_error="Duplicate title",
            )
            self.assertIn("Old Duplicate Title", seen_prompts[0])
            self.assertIn("Prior draft was rejected", seen_prompts[0])
            self.assertEqual(entry["bucket"], "mcp")


if __name__ == "__main__":
    unittest.main()
