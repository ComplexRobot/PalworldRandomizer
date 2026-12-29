# Usage: python3 -B .github/checks/test_groups.py check, in a checkout, python3 -B .github/checks/test_groups.py decide,
# in a checkout that holds the merge of the pull request and its first parent, or python3 -B
# .github/checks/test_groups.py remove <group>, in a job of GitHub.
# Reads TestGroups.txt, whose entries say which groups of tests use a file.
# check fails when no entry covers a tracked file, when an entry that does not start with * decides none and when no
# entry names a group.
# decide tells for each group whether its tests run, with the files that need them or else with the entries that would
# have needed them. They run when the pull request changes a file that the group uses by the entries of the base or by
# its own, and when these entries differ in whether the group uses a file. Sets the output left-out to the groups whose
# tests do not run, each in brackets, after it decided for all of them. The coordinator of the shared Macs asks
# needed_groups and files_and_patterns the same.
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

# The group whose tests a Mac runs outside of tests.yml.
MAC = "mac"
# The tests of each group. Cases are the passing and failing cases that test a check. A new group needs its name behind
# its files in DATA too, and a place in tests.yml.
TESTS = {
    "browser": "Browser start in Chromium, Shared cases in Chrome, Firefox and Safari",
    "desktop": "Desktop start on Windows, Desktop start on Linux under xfwm4 and Mutter",
    MAC: "Tests of the desktop app and of the drivers on macOS",
    "platform-checks": "Platform checks on Windows and Linux",
    "csharp-tests": "C# tests, C# tests of the generated files on Windows",
    "format": "Format",
    "format-cases": "Cases of Format",
    "csharp-rules": "C# rules",
    "csharp-rules-cases": "Cases of C# rules and Abbreviations",
    "linux-packages": "Linux package download",
    "npm-fault-cases": "Cases of Known faults of the npm packages",
    "npm-licenses": "Licenses of the npm packages and its cases",
    "nuget-fault-cases": "Cases of Known faults of the NuGet packages",
    "nuget-licenses": "Licenses of the NuGet packages and its cases",
    "shared-mac": "Shared Mac",
    "crates": "Unused crates, Licenses of the crates and the cases of the job Rust crates",
    "text-cases": "Cases of Text format, Spelling and Phrases",
    "file-cases": "Cases of File types, Publish profiles, Inline scripts and One macOS job per run",
    "python-cases": "Cases of Python rules",
    "rust-cases": "Cases of Rust format, Rust rules and Rust names",
    "build": "Build, Start of the desktop app as Visual Studio does",
    "csharp-style": "C# style cases",
    "renderer-tests": "Renderer tests",
    "license-notices": "License notice tests",
    "page-reports": "Page report script tests",
    "ui": "UI tests",
    "host-scripts": "Desktop host script tests",
    "typescript-rules": "TypeScript rule tests",
    "typescript-summaries": "Cases of TAP summaries",
    "unused-modules": "TypeScript unused modules, exports, types and packages",
}
# The words that stand for several groups in an entry: every group, every group that tests.yml runs, and the groups
# whose tests typescript_tests.sh runs.
SETS = {
    "all": [*TESTS],
    "tests-run": [group for group in TESTS if group != MAC],
    "typescript-folders": ["renderer-tests", "license-notices", "page-reports", "ui", "host-scripts"],
}
# The word for a file that no group uses.
NONE = "none"
# The start of a pattern for files that a tool looks for in any folder, such as its settings.
ANY_FOLDER = "*"


# A pattern of DATA with the names of the groups and SETS behind it.
class Entry(NamedTuple):
    pattern: str
    names: tuple[str, ...]

    # Whether the entry covers the path.
    def covers(self, path):
        return path.startswith(self.pattern) if self.pattern.endswith("/") else fnmatchcase(path, self.pattern)

    # Whether the group uses the files of the entry.
    def serves(self, group):
        return group in self.names or any(group in SETS.get(name, ()) for name in self.names)

    # The entry as DATA could hold it, for a message.
    def __str__(self):
        return f"{self.pattern} = {' '.join(self.names)}"


# The entries in the text of DATA. Raises ValueError on a line that is none, on a heading or a line that stands twice
# and on patterns with an unknown name, with no name or with NONE beside another one.
def read_entries(text):
    sections = configparser.ConfigParser(delimiters="=", interpolation=None)
    sections.optionxform = str

    try:
        sections.read_string(text, DATA)
    except configparser.Error as error:
        raise ValueError(f"{error}. Write each entry once below a heading, as <patterns> = <groups>.") from error

    lines = [(patterns, tuple(names.split())) for heading in sections.sections()
        for patterns, names in sections[heading].items()]

    if wrong := [patterns for patterns, names in lines
        if names != (NONE,) and (not names or set(names) - {*TESTS, *SETS})]:
        raise ValueError(f"The entry {wrong[0]} of {DATA} must name {NONE} or some of {', '.join([*SETS, *TESTS])}.")

    return [Entry(pattern, names) for patterns, names in lines for pattern in patterns.split()]


# The entry in the place of those that cannot be read.
EVERY_FILE = Entry("*", ("all",))


# The entry that decides for the path, the last one that covers it, or None.
def deciding_entry(path, entries):
    return next((entry for entry in reversed(entries) if entry.covers(path)), None)


# The groups that use the file at the path, which are none when no entry covers it.
def groups_of(path, entries):
    entry = deciding_entry(path, entries)
    return {group for group in TESTS if entry is not None and entry.serves(group)}


# Whether an entry names the group itself. The names in SETS alone do not count, because they stand for a new group too.
def is_named(group, entries):
    return any(group in entry.names for entry in entries)


# The paths that git printed for the arguments in the folder, each followed by a NUL character.
def paths(folder, *arguments):
    return git("-C", str(folder), *arguments).decode(ENCODING).split(NUL)[:-1]


# The entries of DATA in the commit of the repo in the folder. Raises ValueError when it has none that can be read, and
# CalledProcessError when git fails, as in a repo that lacks the commit.
def entries_at(folder, commit):
    if not paths(folder, "ls-tree", "--name-only", "-z", commit, DATA):
        raise ValueError(f"The commit {commit} has no {DATA}.")

    try:
        return read_entries(git("-C", str(folder), "show", f"{commit}:{DATA}").decode(ENCODING))
    except ValueError as error:
        raise ValueError(f"{DATA} of the commit {commit} cannot be read: {error}") from error


# The groups that need their tests for each file, after the merge commit in the repo of the folder, and the entries of
# that commit. A file that the merge changes against its first parent needs the groups that use it by the entries of
# either commit, and every other file those whose use of it differs between them. A moved file counts with its old and
# its new path. When the entries of a commit cannot be read, every group needs its tests for each changed file, with a
# warning. Raises CalledProcessError when git fails, as in a repo that lacks one of the commits.
def needed_groups(folder, merge):
    parent, merge = git("-C", str(folder), "rev-parse", f"{merge}^1", merge).decode(ENCODING).split()
    changed = {*paths(folder, "diff", "--name-only", "--no-renames", "-z", parent, merge)}
    tracked = paths(folder, "ls-tree", "-r", "--name-only", "-z", merge)

    try:
        old, new = entries_at(folder, parent), entries_at(folder, merge)
    except ValueError as error:
        print_warning(f"Every group uses every changed file. {error}")
        old = new = [EVERY_FILE]

    needs = {path: (groups_of(path, old), groups_of(path, new)) for path in sorted({*changed, *tracked})}
    return {path: before | after if path in changed else before ^ after for path, (before, after) in needs.items()}, new


# The files for which the group needs its tests, by what needed_groups returned, and the patterns of the entries for the
# group.
def files_and_patterns(group, needs, entries):
    return ([path for path, groups in needs.items() if group in groups],
        [entry.pattern for entry in entries if entry.serves(group)])


# The lines for the log that say whether the tests of the group run, from what files_and_patterns returned.
def explanation(group, used, patterns):
    if used:
        lines = [f"Runs: {TESTS[group]}", "The pull request changes these files, or whether these tests use them:"]
    else:
        lines = [f"Left out: {TESTS[group]}",
            "These tests use none of the changed files. A change of these would have run them:"]

    return "\n".join([*lines, *(f"  {path}" for path in used or patterns)])


# Prints for each group whether its tests run, and then sets the output.
def decide():
    left_out = []
    needs, entries = needed_groups(".", "HEAD")

    for group in TESTS:
        used, patterns = files_and_patterns(group, needs, entries)
        print(explanation(group, used, patterns))

        if not used:
            left_out.append(f"[{group}]")

    with open(os.environ["GITHUB_OUTPUT"], "a", encoding=ENCODING) as output:
        output.write(f"left-out={''.join(left_out)}\n")


# The entries of the checkout in the working folder and the paths of its tracked files. Fails when DATA is missing or
# cannot be read.
def checkout():
    try:
        return read_entries(Path(DATA).read_text(encoding=ENCODING)), paths(".", "ls-files", "-z")
    except FileNotFoundError:
        fail(f"{DATA} is missing. Take it from the base branch, and give each new file an entry in it.")
    except ValueError as error:
        fail(f"{DATA} cannot be read: {error}")


# Deletes the files that the group does not use from the checkout in the working folder.
def remove(group):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        fail("test_groups.py removes files only in a job of GitHub Actions.")

    entries, tracked = checkout()
    unused = [path for path in tracked if group not in groups_of(path, entries)]
    git("--literal-pathspecs", "rm", "-q", "--pathspec-from-file=-", "--pathspec-file-nul",
        data=NUL.join(unused).encode(ENCODING))
    print(f"Removed {len(unused)} of {len(tracked)} files, which the group {group} does not use according to {DATA}.")


# The entries that decide none of the files, each with the entries that decide the files that it covers. An entry that
# starts with ANY_FOLDER is none of them, because its files need not exist yet.
def idle_entries(entries, deciding):
    return {entry: sorted({str(decider) for path, decider in deciding.items() if entry.covers(path)})
        for entry in entries if entry not in deciding.values() and not entry.pattern.startswith(ANY_FOLDER)}


# Exits with 1 when a tracked file has no entry, an entry that does not start with ANY_FOLDER decides no file or no
# entry names a group.
def check():
    entries, tracked = checkout()
    deciding = {path: deciding_entry(path, entries) for path in tracked}
    idle = idle_entries(entries, deciding)
    print(f"{len(tracked)} files checked against {len(entries)} entries.")
    exit_if_any([
        report_any([path for path, entry in deciding.items() if entry is None], f"files without an entry in {DATA}",
            "\n".join(["Which tests use each file? Write its path there with their groups, as in New.py = desktop mac:",
            *(f"  {group}: {tests}" for group, tests in TESTS.items()), "  all: all of these tests",
            f"  tests-run: all of these tests but those of {MAC}",
            f"  typescript-folders: those of {', '.join(SETS['typescript-folders'])}",
            f"  {NONE}: none of these tests"])),
        report_any([str(entry) for entry, later in idle.items() if not later], f"entries in {DATA} that cover no file",
            "Delete each, or correct it when its file has moved."),
        report_any([f"{entry}: {', '.join(later)}" for entry, later in idle.items() if later],
            f"entries in {DATA} that decide no file, each with the later entries that decide its files",
            "Move each below these later entries, or delete it when their groups are right for its files."),
        report_any([group for group in TESTS if not is_named(group, entries)], f"groups that no entry in {DATA} names",
            "Write the name of each there behind the files that its tests use."),
    ])
    print(f"Every file has an entry, every entry decides a file or starts with {ANY_FOLDER}, and each group has files.")


# Runs the command, for the group if it takes one. Fails on the name of no group, which would use no file.
def main(command, *groups):
    if unknown := [group for group in groups if group not in TESTS]:
        fail(f"{', '.join(unknown)} is no group. The groups are {', '.join(TESTS)}.")

    {"check": check, "decide": decide, "remove": remove}[command](*groups)


if __name__ == "__main__":
    main(*sys.argv[1:])
