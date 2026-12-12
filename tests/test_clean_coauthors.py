import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "skills/shippy-chatgpt/scripts/clean_coauthors.py"


class TestCleanCoauthors(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q")
        self.head = None
        self.base = self.stage("Existing history\n\nCo-authored-by: User <user@example.org>")

    def git(self, *args, data=None):
        return subprocess.check_output(
            ["git", *args], cwd=self.root, env=self.env, text=True, input=data
        ).strip()

    def stage(self, message, signature=""):
        (self.root / "file").write_text(message)
        self.git("add", "file")
        tree = self.git("write-tree")
        parent = f"parent {self.head}\n" if self.head else ""
        identity = "Test <test@example.org> 1700000000 +0000"
        payload = (
            f"tree {tree}\n{parent}author {identity}\ncommitter {identity}\n"
            f"{signature}\n{message}\n"
        )
        sha = self.git("hash-object", "-w", "-t", "commit", "--stdin", data=payload)
        self.git("update-ref", "HEAD", sha)
        self.head = sha
        return sha

    def clean(self, *stages):
        return subprocess.run(
            [sys.executable, SCRIPT, self.base, *stages], cwd=self.root, env=self.env,
            text=True, capture_output=True,
        )

    def test_cleans_only_run_preserving_stage_trees_and_other_trailers(self):
        first = self.stage("First")
        second = self.stage("Second\n\nCo-Authored-By: A\nReviewed-by: B\nco-authored-by: C")
        third = self.stage("Third\n\n  CO-AUTHORED-BY: D")
        history = f"{self.base}..HEAD"
        scan = ("log", "-i", "-E", "--grep=^[[:blank:]]*co-authored-by[[:blank:]]*:", "--format=%H", history)
        self.assertEqual(self.git(*scan).splitlines(), [third, second])
        trees = self.git("log", "--format=%T", history)
        result = self.clean(first, second, third)
        self.assertEqual(result.returncode, 0, result.stderr)
        updated = self.git("rev-list", "--reverse", history).splitlines()
        self.assertEqual(result.stdout.strip(), "Co-authors: removed; stage SHAs: " + " ".join(updated))
        self.assertEqual(len(updated), 3)
        self.assertEqual(updated[0], first)
        self.assertEqual(self.git("log", "--format=%T", history), trees)
        self.assertEqual(self.git(*scan), "")
        self.assertEqual(self.git("show", "-s", "--format=%B", updated[1]), "Second\n\nReviewed-by: B")
        self.assertEqual(self.git("show", "-s", "--format=%B", "HEAD"), "Third")
        self.assertEqual(self.git("rev-parse", "HEAD~3"), self.base)
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.clean(*updated).stdout.strip(), "Co-authors: none")
        self.assertEqual(self.git("rev-parse", "HEAD"), updated[-1])

    def assert_blocked(self, *stages):
        before = self.git("rev-parse", "HEAD")
        result = self.clean(*stages)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Co-authors: BLOCKED", result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)

    def test_unrelated_or_missing_stages(self):
        first = self.stage("First\n\nCo-authored-by: A")
        second = self.stage("Unrelated")
        self.assert_blocked(first)
        self.assert_blocked(second)
        self.assert_blocked()

    def test_remote_tracking_ref(self):
        first = self.stage("First\n\nCo-authored-by: A")
        self.git("update-ref", "refs/remotes/origin/main", first)
        self.assert_blocked(first, self.stage("Second"))

    def test_signed_descendant(self):
        first = self.stage("First\n\nCo-authored-by: A")
        self.assert_blocked(first, self.stage("Signed", "gpgsig fake\n"))

    def test_uncommitted_changes(self):
        first = self.stage("First\n\nCo-authored-by: A")
        (self.root / "file").write_text("uncommitted")
        self.assert_blocked(first)
        self.assertEqual((self.root / "file").read_text(), "uncommitted")
