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
from case_tools import commit_all
from checks import TEST_GROUPS
from fake_hub import waiting
from git import git
from merges import Merges
from pull_request import PullRequest

APP = "App/Main.rs"
DOCUMENT = "README.md"
GROUPS = f"/{TEST_GROUPS}\n/App/** desktop mac\n/{DOCUMENT}\n"
# Lists that cannot be read: one in the old form, one with a group that is not in TESTS of test_groups.py, and one with
# a line that is too long for Git, which leaves it out.
UNREADABLE = ("[Files]\nApp/ = desktop mac\n", GROUPS.replace("desktop", "unknown"), f"{GROUPS}/{'x' * 2048} mac\n")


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

        return commit_all(self.folder)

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

    # A changed document and a new file whose line does not name the Mac need none. A file that the Mac uses needs one,
    # and so does one that it uses only before or only after the head changes the list. The log names the patterns or
    # the files once.
    def test_the_files_decide_by_the_lists_of_the_base_and_the_head(self) -> None:
        pull_requests = [self.push(1, {DOCUMENT: "2"}), self.push(2, {"New.txt": "1",
            TEST_GROUPS: f"{GROUPS}/New.txt desktop\n"}), self.push(3, {DOCUMENT: "2", APP: "2"}),
            self.push(4, {TEST_GROUPS: "/**\n", APP: "2"}),
            self.push(5, {TEST_GROUPS: f"{GROUPS}/{DOCUMENT} mac\n"})]
        numbers, log = self.look(*pull_requests)
        self.assertEqual([1, 2], numbers)
        *left_out, third, fourth, fifth = log.split("#")[1:]
        self.assertEqual([True] * 2, ["  /App/**\n" in text for text in left_out])
        self.assertEqual([True] * 3, [name in text for name, text in ((APP, third), (APP, fourth), (DOCUMENT, fifth))])
        self.assertEqual(([1, 2], ""), self.look(*pull_requests))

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

    # The list of the head or of its base cannot be read. The head needs a Mac, the look goes on with the next one,
    # and a warning names the commit.
    def test_an_unreadable_list_needs_a_mac(self) -> None:
        readable = self.base

        for text in UNREADABLE:
            with self.subTest(text=text):
                self.base = readable
                unreadable = self.push(1, {TEST_GROUPS: text})
                merge = git(self.folder, "rev-parse", "HEAD")
                numbers, log = self.look(unreadable, self.push(2, {DOCUMENT: text}))
                self.assertEqual([2], numbers)
                self.assertEqual([True], [merge in line for line in log.splitlines() if "::warning::" in line])
                self.base = self.commit({TEST_GROUPS: text})
                numbers, log = self.look(self.push(1, {DOCUMENT: "2"}))
                self.assertEqual([], numbers)
                self.assertEqual(1, log.count("::warning::"))
                self.assertIn(self.base, log)

    # GitHub gives no answer, which is an error and no decision.
    def test_a_failed_request_is_an_error(self) -> None:
        pull_request = self.push(1, {DOCUMENT: "2"})
        self.folder.rename(self.folder.with_name("away"))

        with self.assertRaises(commands.FAULTS):
            self.look(pull_request)


if __name__ == "__main__":
    unittest.main()
