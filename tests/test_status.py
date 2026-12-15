"""Offline tests for tools/status.py (standard library only; no network). Run: python3 -m unittest discover -s tests"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
import status  # noqa: E402


def repo(name, **kw):
    r = {"name": name, "full_name": "u/" + name, "html_url": "https://github.com/u/" + name, "private": False, "archived": False,
         "disabled": False, "fork": False, "description": "", "stargazers_count": 1, "forks_count": 0,
         "pushed_at": "2026-12-01T00:00:00Z", "default_branch": "main", "open_issues_count": 0}
    r.update(kw)
    return r


class Describe(unittest.TestCase):
    def test_push_counts_commits(self):
        ev = {"type": "PushEvent", "payload": {"size": 2, "ref": "refs/heads/main"}}
        self.assertEqual(status.describe(ev), "pushed 2 commits to main in")

    def test_push_singular_and_missing_size(self):
        ev = {"type": "PushEvent", "payload": {"ref": "refs/heads/x"}}
        self.assertEqual(status.describe(ev), "pushed 1 commit to x in")

    def test_pull_request_merged(self):
        ev = {"type": "PullRequestEvent", "payload": {"pull_request": {"number": 7, "merged": True}}}
        self.assertEqual(status.describe(ev), "merged pull request #7 in")

    def test_unknown_event_is_dropped(self):
        self.assertIsNone(status.describe({"type": "WatchEvent", "payload": {}}))


class Listing(unittest.TestCase):
    def build(self, repos):
        def fake_get(path):
            return repos if path.startswith("/users/u/repos") else []
        saved = (status.get, status.safe, status.ci_state, status.release, status.errors)
        status.get = fake_get
        status.safe = lambda path: []
        status.ci_state = lambda r, b: {"state": "none", "total": 0, "summary": ""}
        status.release = lambda r: {"tag": None, "date": None, "pre": False, "url": None}
        status.errors = 0
        argv = sys.argv
        try:
            with tempfile.TemporaryDirectory() as d:
                out = os.path.join(d, "status.json")
                sys.argv = ["status.py", "u", out]
                status.main()
                with open(out, encoding="utf-8") as f:
                    return json.load(f)
        finally:
            status.get, status.safe, status.ci_state, status.release, status.errors = saved
            sys.argv = argv

    def test_private_archived_and_disabled_are_left_out(self):
        doc = self.build([repo("pub"), repo("priv", private=True), repo("old", archived=True), repo("off", disabled=True)])
        self.assertEqual([r["name"] for r in doc["repos"]], ["pub"])

    def test_forks_are_kept_and_marked(self):
        doc = self.build([repo("f", fork=True)])
        self.assertTrue(doc["repos"][0]["fork"])


class CiState(unittest.TestCase):
    def state(self, conclusions):
        runs = {"check_runs": [{"conclusion": c, "status": "completed"} for c in conclusions]}
        saved = status.safe
        status.safe = lambda path: runs
        try:
            return status.ci_state("u/x", "main")["state"]
        finally:
            status.safe = saved

    def test_cancelled_is_not_a_failure(self):
        self.assertEqual(self.state(["success", "cancelled"]), "ok")

    def test_failure_wins(self):
        self.assertEqual(self.state(["success", "failure"]), "fail")


if __name__ == "__main__":
    unittest.main()
