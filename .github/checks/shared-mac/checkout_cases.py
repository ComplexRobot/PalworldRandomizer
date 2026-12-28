# The cases of the merge that a Mac tests, in repos of their own on Linux.
import subprocess
import tempfile
import unittest
from pathlib import Path

import checkout
from git import git


# A text of six lines with the first and the last one.
def six_lines(first: str, last: str = "6") -> str:
    return f"{first}\n2\n3\n4\n5\n{last}\n"


# The merge of a head into the newest commit of its base, in a repo of its own.
class MergeCases(unittest.TestCase):
    # Commits the text as the one file of the repo, on the parent or on the newest commit.
    def commit(self, text: str, parent: str = "HEAD") -> str:
        if parent != "HEAD":
            git(self.folder, "checkout", "--quiet", parent)

        (self.folder / "file.txt").write_text(text)
        git(self.folder, "add", "file.txt")
        git(self.folder, *checkout.AUTHOR, "commit", "--quiet", "-m", "text")
        return git(self.folder, "rev-parse", "HEAD")

    # Gives each case an empty repo.
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        git(self.folder, "init", "--quiet")

    # The merge holds both changes and has both commits as its parents. A conflict raises Conflict, and an unknown
    # commit another error.
    def test_the_head_is_merged_into_the_newest_base_and_a_conflict_is_told(self) -> None:
        start = self.commit(six_lines("1"))
        head = self.commit(six_lines("one"))
        base = self.commit(six_lines("1", "six"), start)
        checkout.merge(head, base, self.folder)
        self.assertEqual(six_lines("one", "six"), (self.folder / "file.txt").read_text())
        self.assertEqual(f"{base} {head}", git(self.folder, "log", "-1", "--format=%P"))
        other = self.commit(six_lines("uno"), start)

        with self.assertRaises(checkout.Conflict):
            checkout.merge(head, other, self.folder)

        with self.assertRaises(subprocess.CalledProcessError):
            checkout.merge("0" * 40, base, self.folder)

    # The heads below landed as new commits. The change of the head and the later one of the base both stay.
    def test_a_head_is_merged_after_those_that_it_contains_landed_as_new_commits(self) -> None:
        head, landed = self.land_below()
        base = self.commit(six_lines("second", "six"), landed)
        checkout.merge(head, base, self.folder)
        self.assertEqual(six_lines("last", "six"), (self.folder / "file.txt").read_text())
        self.assertEqual(f"{base} {head}", git(self.folder, "log", "-1", "--format=%P"))

    # After the others landed, the base changed the line that the head changes too.
    def test_a_change_after_the_landed_ones_still_conflicts(self) -> None:
        head, landed = self.land_below()
        base = self.commit(six_lines("other"), landed)

        with self.assertRaises(checkout.Conflict):
            checkout.merge(head, base, self.folder)

    # Another pull request landed before the one below the head, so the landed commit holds the changes of both.
    def test_a_head_is_merged_when_another_landed_before_the_one_that_it_contains(self) -> None:
        self.check_merge_after_another(["one", "last"], ["one"])

    # The landed one and the head have two commits each.
    def test_a_head_with_further_commits_is_merged_when_another_landed_before(self) -> None:
        self.check_merge_after_another(["one", "first", "second", "last"], ["first"])

    # Both heads below landed after another pull request.
    def test_a_head_is_merged_when_another_landed_before_the_two_that_it_contains(self) -> None:
        self.check_merge_after_another(["one", "second", "last"], ["one", "second"])

    # The head also changes the line that the other pull request changed.
    def test_a_change_of_another_that_landed_before_still_conflicts(self) -> None:
        below, base = self.land_after_another(["one"], ["one"])
        head = self.commit(six_lines("last", "sixth"), below)

        with self.assertRaises(checkout.Conflict):
            checkout.merge(head, base, self.folder)

    # The head took a change back that landed meanwhile. GitHub keeps the change, and so does the merge for the browser
    # app, while the one for the desktop app takes it back.
    def test_the_merge_of_a_tests_run_is_the_one_that_github_made(self) -> None:
        start = self.commit("1\n")
        self.commit("2\n")
        self.commit("one\n")
        head = self.commit("1\n")
        landed = self.commit("one\n", start)

        for merge, expected in ((checkout.merge_plainly, "one\n"), (checkout.merge, "1\n")):
            merge(head, landed, self.folder)
            self.assertEqual(expected, (self.folder / "file.txt").read_text())

    # Stacks three heads, lands the first, merges that commit into the third, and lands the second. Returns the third
    # head and the commit that landed last.
    def land_below(self) -> tuple[str, str]:
        start = self.commit(six_lines("1"))
        self.commit(six_lines("one"))
        self.commit(six_lines("first"))
        second = self.commit(six_lines("second"))
        first_landed = self.commit(six_lines("first"), start)
        git(self.folder, "checkout", "--quiet", second)
        git(self.folder, *checkout.AUTHOR, "merge", "--quiet", "--strategy=ours", "--no-edit", first_landed)
        head = self.commit(six_lines("last"))
        return head, self.commit(six_lines("second"), first_landed)

    # Checks that the merge holds the change of the head and that of the other pull request.
    def check_merge_after_another(self, stack: list[str], landed: list[str]) -> None:
        head, base = self.land_after_another(stack, landed)
        checkout.merge(head, base, self.folder)
        self.assertEqual(six_lines(stack[-1], "six"), (self.folder / "file.txt").read_text())
        self.assertEqual(f"{base} {head}", git(self.folder, "log", "-1", "--format=%P"))

    # Stacks a commit for each first line, lands another pull request, which changes the last line, and then lands the
    # commits with the landed first lines. Returns the newest commit of the stack and the one that landed last.
    def land_after_another(self, stack: list[str], landed: list[str]) -> tuple[str, str]:
        start = self.commit(six_lines("1"))
        head = [self.commit(six_lines(first)) for first in stack][-1]
        self.commit(six_lines("1", "six"), start)
        return head, [self.commit(six_lines(first, "six")) for first in landed][-1]


if __name__ == "__main__":
    unittest.main()