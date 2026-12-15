import unittest
from unittest.mock import patch
from automation import catalog
from publish import render


class MarketplaceTests(unittest.TestCase):
    sha = "e" * 40
    issue = {"user": {"login": "alice"}, "state": "open", "number": 17,
             "title": "[Marketplace] demo", "comments": 1}
    command = {"user": {"login": catalog.OWNER}, "body": "/aprobar alice/demo-dot@" + sha}

    def test_consent_and_moderation(self):
        self.assertEqual(catalog.approval(self.issue, [self.command]), ("alice", "demo-dot", self.sha))
        for invalid in [dict(self.command, user={"login": "alice"}),
                        dict(self.command, body="/aprobar bob/demo-dot@" + self.sha),
                        dict(self.command, body="/aprobar alice/demo-dot@main")]:
            self.assertIsNone(catalog.approval(self.issue, [invalid]))
        self.assertIsNone(catalog.approval(self.issue, [self.command, dict(self.command, body="/retirar")]))

    def test_closed_issue_removes_entry(self):
        with patch.object(catalog, "pages", return_value=[dict(self.issue, state="closed")]):
            self.assertEqual(catalog.community(), [])

    def fake(self, path, raw=False):
        if path.endswith("/demo-dot"):
            return dict(full_name="alice/demo-dot", default_branch="main", private=False, archived=False, fork=False, stargazers_count=3)
        if "/commits/" in path:
            return dict(sha=self.sha, parents=[dict(sha="b"*40)], author=dict(login="github-actions[bot]"),
                        commit=dict(committer=dict(date="2026-01-02")))
        if "bundle.yml?" in path:
            return render("org/demo", "a"*40, "", "c"*40).encode() + self.extra
        if "compare/" in path:
            return {"status": "ahead"}
        if "/contents/automation/" in path:
            return (catalog.OUTPUT.parents[1]/"automation/bundle.yml.in").read_bytes().replace(b"\r\n", b"\n")
        if "/runs?" in path:
            return dict(workflow_runs=[dict(head_sha="b"*40, head_branch="main", id=44,
                                           run_started_at="2026-01-01", updated_at="2026-01-03")])
        if "/jobs?" in path:
            return dict(jobs=[dict(name=n, conclusion="success") for n in self.jobs])
        raise AssertionError(path)

    @patch.object(catalog, "card", return_value=dict(url="https://github.com/alice/demo-dot",
                                                    source="https://github.com/org/demo", subdir=""))
    def test_admission(self, card):
        self.extra = b""
        self.jobs = ["build", "publish", "validate / Linux amd64 · native stdio"]
        def check():
            return catalog.community_card("alice", "demo-dot", self.sha, 17)
        with patch.object(catalog, "github", self.fake):
            with self.assertRaises(ValueError):
                check()
            self.jobs.append("validate / Linux arm64 · native stdio")
            self.assertEqual(check()["publisher"], "alice")
            self.extra = b"  unexpected: true"
            with self.assertRaises(ValueError):
                check()
