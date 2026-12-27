# The checkouts of a pull request: its merge into the newest commit of the base branch, made here, because GitHub's own
# merge stays that into an older one for hours after the branch moved, and the merge that GitHub made for a Tests run.
import os
import subprocess
from pathlib import Path

from git import fetch, git

AUTHOR = ("-c", "user.name=Checks on macOS", "-c", "user.email=checks@localhost")


# The head and its base branch changed the same lines.
class Conflict(Exception):
    pass


# The commit is not in the history of the base branch.
class ForeignCommit(Exception):
    pass


# Merges the head into the newest commit of the base branch in the folder and checks the merge out, whose first parent
# is that commit. Returns the subject and the parents of the merge.
def check_out(head: str, base: str, folder: Path) -> str:
    merge(head, fetch_both(head, base, folder), folder)
    return described(folder)


# Merges the head into the commit of the base branch in the folder, as GitHub did for the Tests run that names the
# commit, and checks the merge out. Returns its subject and its parents. Raises ForeignCommit for a commit, or any other
# text, that is not in the history of the base branch.
def check_out_tested(head: str, base: str, commit: str, folder: Path) -> str:
    if commit not in git(folder, "rev-list", fetch_both(head, base, folder)).splitlines():
        raise ForeignCommit

    merge_plainly(head, commit, folder)
    return described(folder)


# Fetches the head and the base branch into a new repo in the folder, and returns the ref of the branch.
def fetch_both(head: str, base: str, folder: Path) -> str:
    branch = f"refs/remotes/origin/{base}"
    folder.mkdir(parents=True)
    git(folder, "init", "--quiet")
    git(folder, "remote", "add", "origin", f"https://github.com/{os.environ['GITHUB_REPOSITORY']}.git")
    fetch(folder, "origin", f"+refs/heads/{base}:{branch}", head)
    return branch


# The subject and the parents of the commit that is checked out in the folder.
def described(folder: Path) -> str:
    return git(folder, "log", "-1", "--format=%s, parents %P")


# Merges the head into the base, both of which the repo in the folder has, and checks the merge out. Commits of the head
# that landed as new ones cause no conflict.
def merge(head: str, base: str, folder: Path) -> None:
    join_landed(head, base, folder)
    merge_plainly(head, base, folder)


# Merges the head into the base as GitHub does, and checks the merge out.
def merge_plainly(head: str, base: str, folder: Path) -> None:
    git(folder, "checkout", "--quiet", "--detach", base)

    try:
        git(folder, *AUTHOR, "merge", "--quiet", "--no-ff", "-m", f"Merge {head} into {base}", head)
    except subprocess.CalledProcessError as failure:
        if git(folder, "ls-files", "--unmerged"):
            raise Conflict from failure

        raise


# Makes each commit of the head the only parent of the commit of the base that holds the same files. A pull request
# lands as one new commit, so without this git finds a conflict in a head that contains the landed one and changes its
# lines.
def join_landed(head: str, base: str, folder: Path) -> None:
    contained = dict(line.split() for line in git(folder, "log", "--format=%T %H", f"{base}..{head}").splitlines())

    for line in git(folder, "log", "--format=%T %H", f"{head}..{base}").splitlines():
        files, landed = line.split()

        if files in contained:
            git(folder, "replace", "--graft", landed, contained[files])