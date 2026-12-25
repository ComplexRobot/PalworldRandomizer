# Runs git in a folder.
import subprocess
from pathlib import Path

GIT_SECONDS = 300


# What git printed for the arguments in the folder.
def git(folder: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(folder), *arguments], check=True, stdout=subprocess.PIPE, text=True,
        timeout=GIT_SECONDS).stdout.strip()