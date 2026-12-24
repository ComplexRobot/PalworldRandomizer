# The checkout of a pull request as GitHub merges it for a Tests run, but made here, because GitHub's own merge stays
# that into an older base branch for hours after that branch moved.
import os
import subprocess
from pathlib import Path

import commands

GIT_SECONDS = 300
AUTHOR = ("-c", "user.name=Checks on macOS", "-c", "user.email=checks@localhost")


# The head and its base branch changed the same lines.
class Conflict(Exception):
    pass


# Merges the head into the newest commit of the base branch in the folder and checks the merge out, whose first parent
# is that commit.
def check_out(head: str, base: str, folder: Path) -> None:
    folder.mkdir(parents=True)
    git(folder, "init", "--quiet")
    git(folder, "remote", "add", "origin", f"https://github.com/{os.environ['GITHUB_REPOSITORY']}.git")
    commands.run(["git", "-C", str(folder), "fetch", "--quiet", "--no-tags", "origin",
        f"+refs/heads/{base}:refs/remotes/origin/{base}", head], GIT_SECONDS)
    merge(head, f"refs/remotes/origin/{base}", folder)
    print(f"Checked out {git(folder, 'log', '-1', '--format=%s, parents %P')}.", flush=True)


# Merges the head into the base, both of which the repo in the folder has, and checks the merge out.
def merge(head: str, base: str, folder: Path) -> None:
    join_landed(head, base, folder)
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


# What git printed for the arguments in the folder.
def git(folder: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(folder), *arguments], check=True, stdout=subprocess.PIPE, text=True,
        timeout=GIT_SECONDS).stdout.strip()