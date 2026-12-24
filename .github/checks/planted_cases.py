# The cases of a check that each plant a fault in tracked files, for the scripts *_cases.py. Each case is planted alone,
# committed, because format.sh compares the C# files with HEAD, and undone with git reset --hard before the next. A case
# that must pass exits 0, and a case that must fail exits nonzero, and each prints each of its lines exactly once.
import collections
import subprocess
import sys

from git_command import git
from report import fail_on_any, print_quietly
from text_files import ENCODING

COMMITTER = ["-c", "user.name=Planted cases", "-c", "user.email=planted-cases@example.invalid"]

# A case of a check: its name, whether it must pass, the plantings that make it, none for the clean tree, and the lines
# it must print once each.
Case = collections.namedtuple("Case", ["name", "passes", "plants", "lines"])


# The text of the file at the path.
def read(path):
    with open(path, encoding=ENCODING, newline="") as file:
        return file.read()


# Writes the text to the file at the path.
def write(path, text):
    with open(path, "w", encoding=ENCODING, newline="") as file:
        file.write(text)


# A planting that replaces the one place of old in the file at the path with new.
def replace(path, old, new):
    # Fails when the file does not hold old once.
    def plant():
        text = read(path)

        if text.count(old) != 1:
            raise ValueError(f"{path} holds {old!r} {text.count(old)} times, not once")

        write(path, text.replace(old, new))

    return plant


# A planting that adds the text, which ends in a line break, to the end of each file at the paths, and the number that
# the last line of the text gets in each file, by path.
def append(paths, text):
    # Adds the text to each file.
    def plant():
        for path in paths:
            write(path, read(path) + text)

    return plant, {path: (read(path) + text).count("\n") for path in paths}


# A planting that puts the text before the start of the file at the path.
def prepend(path, text):
    return lambda: write(path, text + read(path))


# The command that runs the check in the module with this Python.
def python_command(module):
    return [sys.executable, "-B", module.__file__]


# Plants the case, commits it, runs the command and undoes the case. Returns what did not end as it must.
def run_case(command, base, case):
    failures = []

    for plant in case.plants:
        plant()

    if case.plants:
        if not git("status", "--porcelain", "--untracked-files=no"):
            failures.append(f"{case.name}: planting the case changed nothing")

        git(*COMMITTER, "commit", "-q", "-a", "-m", case.name)

    run = subprocess.run(command, capture_output=True, text=True, encoding=ENCODING)
    git("reset", "-q", "--hard", base)
    output = run.stdout + run.stderr
    print(f"::group::{case.name}")
    print_quietly(output)
    print("::endgroup::")
    print(f"{case.name}: the check exited {run.returncode}")

    if case.passes and run.returncode:
        failures.append(f"{case.name}: the check exited {run.returncode}, not 0")

    if not case.passes and not run.returncode:
        failures.append(f"{case.name}: the check exited 0, not nonzero")

    printed = output.split("\n")
    return failures + [f"{case.name}: {printed.count(line)} lines read {line!r}, not 1" for line in case.lines
        if printed.count(line) != 1]


# Runs the command for each case. Fails when one did not end as it must.
def run_cases(check, command, cases):
    base = git("rev-parse", "HEAD").decode(ENCODING).strip()
    failures = [failure for case in cases for failure in run_case(command, base, case)]
    fail_on_any(failures, f"cases of the check {check} did not end as they must")
    print(f"Every case of the check {check} passed or failed as it must, with each of its lines once.")
