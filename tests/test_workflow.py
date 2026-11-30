import unittest
from pathlib import Path

WORKFLOW = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "rack.yml").read_text()


class WorkflowTest(unittest.TestCase):
    def test_keeps_its_own_schedule_alive(self):
        # GitHub disables scheduled workflows after 60 days without repo activity, and nights
        # with no new release make no commit. Re-enabling the workflow each run resets that timer.
        self.assertIn("actions: write", WORKFLOW)
        self.assertIn("actions/workflows/rack.yml/enable", WORKFLOW)

    def test_commits_only_rack_svg(self):
        self.assertIn("git add rack.svg", WORKFLOW)
        self.assertIn("git diff --staged --quiet ||", WORKFLOW)


if __name__ == "__main__":
    unittest.main()
