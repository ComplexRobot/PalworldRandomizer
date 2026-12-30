# What several files of cases share.
import time
from pathlib import Path

import processes
from checkout import AUTHOR
from git import git


# Whether a process of this user runs with the command, a second after a kill took effect.
def runs(command: str) -> bool:
    time.sleep(1)
    return any(processes.command(process) == command for process in processes.running())


# Commits all files of the repo in the folder on top of the commit that is checked out, and returns the new one.
def commit_all(folder: Path) -> str:
    git(folder, "add", "--all")
    git(folder, *AUTHOR, "commit", "--quiet", "-m", "text")
    return git(folder, "rev-parse", "HEAD")
