# The cases of the heads that need no Mac, by the merges that GitHub makes of them. A repo on Linux stands for GitHub.
import contextlib
import io
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

import checkout
import commands
from checks import TEST_GROUPS
from fake_hub import waiting
from git import git
from merges import Merges
from pull_request import PullRequest

APP = "App/Main.rs"
DOCUMENT = "README.md"
GROUPS = f"[browser desktop mac]\n{TEST_GROUPS}\n\n[desktop mac]\nApp/\n\n[none]\n{DOCUMENT}\n"


# What Merges says of the pull requests in the repo.
class MergesCases(unittest.TestCase):
    # Gives each case a repo with a base commit, which also gives single files as GitHub does, and no second try.
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name, "repo")
        self.folder.mkdir()
        git(self.folder, "init", "--quiet")

        for name in ("allowFilter", "allowAnySHA1InWant"):
            git(self.folder, "config", f"uploadpack.{name}", "true")

        self.base = self.commit({TEST_GROUPS: GROUPS, APP: "1", DOCUMENT: "1"})
        self.merges = Merges(self.folder.as_uri())
        patch = mock.patch.object(commands, "PAUSES", ())
        patch.start()
        self.addCleanup(patch.stop)

    # Commits the texts of the files at the paths on top of the commit that is checked out, and returns the new one.
    def commit(self, texts: dict[str, str]) -> str:
        for path, text in texts.items():
            (self.folder / path).parent.mkdir(parents=True, exist_ok=True)
            (self.folder / path).write_text(text)

        git(self.folder, "add", "--all")
        git(self.folder, *checkout.AUTHOR, "commit", "--quiet", "-m", "text")
        return git(self.folder, "rev-parse", "HEAD")

    # The pull request with the number whose head changes the files at the paths. GitHub merges it if the case says so.
    def push(self, number: int, texts: dict[str, str], is_merged: bool = True) -> PullRequest:
        git(self.folder, "checkout", "--quiet", "--detach", self.base)
        head = self.commit(texts)

        if is_merged:
            checkout.merge_plainly(head, self.base, self.folder)
            git(self.folder, "update-ref", f"refs/pull/{number}/merge", "HEAD")

        return replace(waiting(number), head=head)

    # The numbers of the pull requests that need no Mac, and what the look printed.
    def look(self, *pull_requests: PullRequest) -> tuple[list[int], str]:
        with contextlib.redirect_stdout(io.StringIO()) as log:
            heads = self.merges.unneeded(list(pull_requests))

        return [each.number for each in pull_requests if each.head in heads], log.getvalue()

    # A changed document needs no Mac. A file that the Mac uses and one without an entry need one, also when the head
    # gives them other entries. The log names the entries or the files once.
    def test_the_files_decide_by_the_entries_of_the_base(self) -> None:
        heads = [self.push(1, {DOCUMENT: "2"}), self.push(2, {DOCUMENT: "2", APP: "2"}), self.push(3, {"New.txt": "1"}),
            self.push(4, {TEST_GROUPS: "[none]\n*\n", APP: "2"})]
        numbers, log = self.look(*heads)
        self.assertEqual([1], numbers)
        left_out, *needed = log.split("#")[1:]
        self.assertIn("  App/\n", left_out)
        self.assertEqual([True] * 3, [name in text for name, text in zip((APP, "New.txt", TEST_GROUPS), needed)])
        self.assertEqual(([1], ""), self.look(*heads))

    # GitHub has not merged the head yet, or still shows the merge of the head before a push. Once it shows the new one,
    # that decides.
    def test_a_head_without_its_own_merge_needs_a_mac(self) -> None:
        old = self.push(1, {DOCUMENT: "2"}, is_merged=False)
        self.assertEqual(([], ""), self.look(old))
        self.push(1, {DOCUMENT: "2"})
        pushed = self.push(1, {DOCUMENT: "3"}, is_merged=False)
        self.assertEqual(([], ""), self.look(pushed))
        self.assertEqual([1], self.look(self.push(1, {DOCUMENT: "3"}))[0])
        self.assertEqual([], self.look(self.push(1, {APP: "3"}))[0])

    # The base has no entries, or some that nobody can read, for which a warning names it.
    def test_a_base_without_readable_entries_needs_a_mac(self) -> None:
        for text in ("[unknown]\nApp/\n", "App/\n", f"{GROUPS}[none]\n", None):
            with self.subTest(text=text):
                git(self.folder, "checkout", "--quiet", "--detach", self.base)

                if text is None:
                    git(self.folder, "rm", "--quiet", TEST_GROUPS)

                self.base = self.commit({TEST_GROUPS: text} if text else {APP: "0"})
                numbers, log = self.look(self.push(1, {DOCUMENT: "2"}))
                self.assertEqual([], numbers)
                self.assertEqual(text is not None, "::warning::" in log and self.base in log)

    # GitHub gives no answer, which is an error and no decision.
    def test_a_failed_request_is_an_error(self) -> None:
        head = self.push(1, {DOCUMENT: "2"})
        self.folder.rename(self.folder.with_name("away"))

        with self.assertRaises(commands.FAULTS):
            self.look(head)


if __name__ == "__main__":
    unittest.main()
