# Runs git in a folder.
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import commands

GIT_SECONDS = 300


# What git printed for the arguments in the folder.
def git(folder: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(folder), *arguments], check=True, stdout=subprocess.PIPE, text=True,
        timeout=GIT_SECONDS).stdout.strip()


# Starts an empty repo without a checkout in a temporary folder, which goes with the returned object.
def start_bare_repo() -> TemporaryDirectory:
    folder = TemporaryDirectory()
    git(Path(folder.name), "init", "--quiet", "--bare")
    return folder


# Fetches what the arguments name, a remote and then its branches or commits, into the repo in the folder. Tries again
# when GitHub or the network fails.
def fetch(folder: Path, *arguments: str) -> None:
    commands.run(["git", "-C", str(folder), "fetch", "--quiet", "--no-tags", *arguments], GIT_SECONDS)