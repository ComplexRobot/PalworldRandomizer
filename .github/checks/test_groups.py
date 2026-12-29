# Usage: python3 -B .github/checks/test_groups.py check, in a checkout, python3 -B .github/checks/test_groups.py decide
# <group>..., in a checkout that holds the merge of the pull request and its first parent, or python3 -B
# .github/checks/test_groups.py remove <group>, in a job of GitHub.
# Reads TestGroups.txt, whose entries say which groups of tests use a file.
# check fails when no entry covers a tracked file and when an entry decides no file.
# decide tells for each group whether its tests run, with the changed files that need them or else with the entries that
# would have needed them. Sets the output <group>-left-out to yes for each group whose tests do not run, after it
# decided for all of them. The coordinator of the shared Macs asks changes and used_changes the same.
# remove deletes the files that the group does not use from the checkout in the working folder, so that its tests fail
# when they need one of them. Refuses to run outside GitHub Actions.
import configparser
import os
import sys
from fnmatch import fnmatchcase
from pathlib import Path
from typing import NamedTuple

from git_command import git
from report import exit_if_any, fail, print_warning, report_any
from text_files import ENCODING, NUL

DATA = ".github/checks/TestGroups.txt"

# The tests of each group.
TESTS = {
    "browser": "Browser start in Chromium, Shared cases in Chrome, Firefox and Safari",
    "desktop": "Desktop start on Windows, Desktop start on Linux under xfwm4 and Mutter",
    "mac": "Tests of the desktop app and of the drivers on macOS",
}
# The heading of the files that no group uses.
NONE = "none"


# A line of DATA with the groups of its heading.
class Entry(NamedTuple):
    pattern: str
    groups: tuple[str, ...]

    # Whether the entry covers the path.
    def covers(self, path):
        return path.startswith(self.pattern) if self.pattern.endswith("/") else fnmatchcase(path, self.pattern)

    # The entry with its heading, for a message.
    def __str__(self):
        return f"{self.pattern} below [{' '.join(self.groups)}]"


# The entries in the text of DATA. Raises ValueError on a heading that names neither NONE nor groups alone, on a
# heading or an entry below it that stands twice, and on an entry without a heading.
def read_entries(text):
    sections = configparser.ConfigParser(allow_no_value=True, delimiters="=")
    sections.optionxform = str

    try:
        sections.read_string(text, DATA)
    except configparser.Error as error:
        raise ValueError(f"{error}. Write each heading once and each entry once below it.") from error

    if wrong := [heading for heading in sections.sections() if heading != NONE and set(heading.split()) - {*TESTS}]:
        raise ValueError(f"The heading [{wrong[0]}] of {DATA} must name {NONE} or some of {', '.join(TESTS)}.")

    return [Entry(pattern, tuple(heading.split())) for heading in sections.sections() for pattern in sections[heading]]


# The entry that decides for the path, the last one that covers it, or None.
def deciding_entry(path, entries):
    return next((entry for entry in reversed(entries) if entry.covers(path)), None)


# Whether the group uses the file at the path. It counts as used when no entry covers it.
def is_used(group, path, entries):
    entry = deciding_entry(path, entries)
    return entry is None or group in entry.groups


# The paths that git printed for the arguments in the folder, each followed by a NUL character.
def paths(folder, *arguments):
    return git("-C", str(folder), *arguments).decode(ENCODING).split(NUL)[:-1]


# The files that the merge commit in the repo of the folder changes against its first parent, and the entries of DATA in
# that parent. Without DATA the parent has no entries, so that every group uses every file, and the same goes for
# entries that cannot be read, with a warning. A moved file counts with its old and its new path. Raises
# CalledProcessError when git fails, as in a repo that lacks one of the commits.
def changes(folder, merge):
    parent = git("-C", str(folder), "rev-parse", f"{merge}^1").decode(ENCODING).strip()
    changed = paths(folder, "diff", "--name-only", "--no-renames", "-z", parent, merge)

    if not paths(folder, "ls-tree", "--name-only", "-z", parent, DATA):
        return changed, []
    data = git("-C", str(folder), "show", f"{parent}:{DATA}")

    try:
        return changed, read_entries(data.decode(ENCODING))
    except ValueError as error:
        print_warning(f"Every changed file counts as used, because {DATA} of the base commit {parent} cannot be read: "
            f"{error}")
        return changed, []


# The changed files that the group uses by the entries, and the patterns of the entries for the group.
def used_changes(group, changed, entries):
    return ([path for path in changed if is_used(group, path, entries)],
        [entry.pattern for entry in entries if group in entry.groups])


# The lines for the log that say whether the tests of the group run, from what used_changes returned.
def explanation(group, used, patterns):
    if used:
        lines = [f"Runs: {TESTS[group]}", "These changed files need them:"]
    else:
        lines = [f"Left out: {TESTS[group]}",
            "These tests use none of the changed files. A change of these would have run them:"]

    return "\n".join([*lines, *(f"  {path}" for path in used or patterns)])


# Prints for each group whether its tests run, and then sets the outputs.
def decide(*groups):
    left_out = []
    changed, entries = changes(".", "HEAD")

    for group in groups:
        used, patterns = used_changes(group, changed, entries)
        print(explanation(group, used, patterns))

        if not used:
            left_out.append(group)

    with open(os.environ["GITHUB_OUTPUT"], "a", encoding=ENCODING) as output:
        output.writelines(f"{group}-left-out=yes\n" for group in left_out)


# The entries of the checkout in the working folder and the paths of its tracked files. Fails on entries that cannot be
# read.
def checkout():
    try:
        return read_entries(Path(DATA).read_text(encoding=ENCODING)), paths(".", "ls-files", "-z")
    except ValueError as error:
        fail(error)


# Deletes the files that the group does not use from the checkout in the working folder.
def remove(group):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        fail("test_groups.py removes files only in a job of GitHub Actions.")

    entries, tracked = checkout()
    unused = [path for path in tracked if not is_used(group, path, entries)]
    git("--literal-pathspecs", "rm", "-q", "--pathspec-from-file=-", "--pathspec-file-nul",
        data=NUL.join(unused).encode(ENCODING))
    print(f"Removed {len(unused)} of {len(tracked)} files, which the group {group} does not use according to {DATA}.")


# Exits with 1 when a tracked file has no entry or an entry decides no file.
def check():
    entries, tracked = checkout()
    deciding = {path: deciding_entry(path, entries) for path in tracked}
    # Each entry that decides no file, with the entries that decide the files that it covers.
    idle = {entry: sorted({str(deciding[path]) for path in tracked if entry.covers(path)})
        for entry in entries if entry not in deciding.values()}
    print(f"{len(tracked)} files checked against {len(entries)} entries.")
    exit_if_any([
        report_any([path for path, entry in deciding.items() if entry is None], f"files without an entry in {DATA}",
            "\n".join([f"Which tests use each file? Write its path in {DATA} below the heading of their groups:",
            *(f"  {group}: {tests}" for group, tests in TESTS.items()), f"  {NONE}: none of these tests",
            "A heading can name several groups, such as [desktop mac]."])),
        report_any([str(entry) for entry, later in idle.items() if not later], f"entries in {DATA} that cover no file",
            "Delete each, or correct it when its file has moved."),
        report_any([f"{entry}: {', '.join(later)}" for entry, later in idle.items() if later],
            f"entries in {DATA} that decide no file, each with the later entries that decide its files",
            "Move each below these later entries, with its whole section when they stand below another heading, "
            "because a heading stands only once. Delete it when their groups are right for its files."),
    ])
    print("Every file has an entry, and every entry decides a file.")


# Runs the command for the groups. Fails on the name of no group, which would use no file.
def main(command, *groups):
    if unknown := [group for group in groups if group not in TESTS]:
        fail(f"{', '.join(unknown)} is no group. The groups are {', '.join(TESTS)}.")

    {"check": check, "decide": decide, "remove": remove}[command](*groups)


if __name__ == "__main__":
    main(*sys.argv[1:])
