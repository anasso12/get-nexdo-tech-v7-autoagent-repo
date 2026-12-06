import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github" / "workflows"


class TestWorkflowSecurity(unittest.TestCase):
    def test_no_untrusted_pr_triggers_and_repo_guard_on_write_or_secrets(self):
        for wf in sorted(WORKFLOWS.glob("*.yml")):
            txt = wf.read_text(encoding="utf-8")
            self.assertNotIn("\t", txt, f"Tab indentation in {wf.name}")
            self.assertNotIn("cache: 'pip'", txt, f"Unsupported pip cache without lockfile in {wf.name}")
            self.assertIsNone(
                re.search(r"^\s*(pull_request|pull_request_target|issue_comment)\s*:", txt, re.M),
                f"Untrusted PR/comment trigger disallowed in {wf.name}",
            )
            has_write = "contents: write" in txt
            has_secret = "secrets." in txt
            if has_write or has_secret:
                self.assertIn(
                    "github.repository == 'anasso12/get-nexdo-tech-v7-autoagent-repo'",
                    txt,
                    f"Missing repository guard in {wf.name}",
                )


if __name__ == "__main__":
    unittest.main()
