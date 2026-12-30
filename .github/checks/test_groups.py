# Usage: python3 -B .github/checks/test_groups.py check, in a checkout, python3 -B .github/checks/test_groups.py decide,
# in a checkout that holds the merge of the pull request and its first parent, or python3 -B
# .github/checks/test_groups.py remove <group>, in a job of GitHub.
# Reads TestGroups.gitattributes, whose lines say which groups of tests use a file. Git matches its patterns and puts
# its words and lines together.
# check fails when no line that starts with / covers a tracked file, when such a line changes nothing or only lists a
# file without a group, when a word stands in no line, when all or tests-run has a group too few or too many, and when
# no line names a group.
# decide tells for each group whether its tests run, with the files that need them or else with the patterns that would
# have needed them. They run when the pull request changes a file that the group uses by the list of the base or by its
# own, and when these lists differ in whether the group uses a file. Sets the output left-out to the groups whose tests
# do not run, each in brackets, after it decided for all of them. The coordinator of the shared Macs asks needed_groups
# and files_and_patterns the same.
# remove deletes the files that the group does not use from the checkout in the working folder, so that its tests fail
# when they need one of them. Refuses to run outside GitHub Actions.
import os
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

from git_command import SET, attribute_values, git, git_run
from report import exit_if_any, fail, print_warning, report_any
from text_files import ENCODING, NUL

DATA = ".github/checks/TestGroups.gitattributes"

# The group whose tests a Mac runs outside of tests.yml.
MAC = "mac"
# The tests of each group. Cases are the passing and failing cases that test a check. A new group needs its name behind
# its files and in tests-run, or in a word of it, in DATA too, and a place in tests.yml.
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
# The words of DATA whose groups the check compares with TESTS: every group, and every group that tests.yml runs.
SETS = {"all": {*TESTS}, "tests-run": {*TESTS} - {MAC}}
# The word for a file that no group uses, which DATA defines without a group.
NONE = "only-text-checks"
# The start of a line that defines a word for several groups.
DEFINITION = "[attr]"
# The start of a pattern for certain files or folders. Every other pattern stands for a kind of file in any folder.
ROOT = "/"
# The start of a pattern for a kind of file by the folder that it lies in.
ANY_FOLDER = "**/"
# What stands before a group that a line takes away.
MINUS = "-"
# What stands before a negative pattern, which Git does not allow in such a list.
NEGATION = "!"


# A line of DATA with a pattern, the names behind it and the groups that these give a file.
class Line(NamedTuple):
    pattern: str
    names: list[str]
    groups: set[str]

    # Whether the pattern stands for certain files or folders.
    def is_rooted(self):
        return self.pattern.startswith(ROOT)

    # The line as it stands in DATA.
    def __str__(self):
        return " ".join([self.pattern, *self.names])


# What DATA says: the lines that define its words, the groups of each word, the other lines, and the groups that use
# each file that was asked for.
class Uses(NamedTuple):
    definitions: list[str]
    words: dict[str, set[str]]
    lines: list[Line]
    groups: dict[str, set[str]]


# The names that Git gives each of the files by the lines of a list like DATA, without those that a minus takes away.
# Nothing but the lines counts, because Git reads them for an empty repo, without its variables and without the
# attributes of this computer, and no setting of this computer changes how it reads them.
# Raises ValueError when Git leaves out a line, of which it only warns.
def names_by_git(lines, files):
    with tempfile.TemporaryDirectory() as folder:
        data = Path(folder, "list")
        data.write_text("\n".join(lines), encoding=ENCODING, newline="")
        environment = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        environment["GIT_ATTR_NOSYSTEM"] = "1"
        git_run("init", "-q", "--bare", "--template=", f"{data}.git", environment=environment)
        run = git_run("-C", f"{data}.git", "--git-dir=.", "-c", f"core.attributesFile={data}", "-c",
            "core.ignoreCase=false", "check-attr", "-z", "--stdin", "--all", data=NUL.join(files).encode(ENCODING),
            environment=environment)

    if run.stderr:
        raise ValueError(f"Git says: {run.stderr.decode(ENCODING).replace(str(data), DATA).strip()}")

    names = {file: set() for file in files}

    for file, name, value in attribute_values(run.stdout):
        if value == SET:
            names[file].add(name)

    return names


# What is wrong with the line of DATA that has these parts, or None. The words are those that DATA defines.
def fault(parts, words):
    start, *names = parts
    word = start.removeprefix(DEFINITION)

    if word != start and (words.count(word) > 1 or word in TESTS):
        return f"defines {word}, a name that is taken. Give each word one line and a name that no group has."

    if start.startswith(NEGATION):
        return (f"starts with {NEGATION}, which these patterns do not allow. A {MINUS} before a group takes the group "
            "away.")

    if word == start and "/" in start and not start.startswith((ROOT, ANY_FOLDER)):
        return f"must start with {ROOT}, or with {ANY_FOLDER} for a kind of file in any folder."

    if NONE in names and (len(names) > 1 or not start.startswith(ROOT)):
        return f"must have {NONE} alone, behind a pattern that starts with {ROOT}. A minus takes away one group."

    if taken := [name for name in names if name.startswith(MINUS) and name[1:] in {*words} - TESTS.keys()]:
        return f"takes away the word {taken[0][1:]}. Take away its groups one by one, each behind a minus of its own."

    known = [*words, *TESTS]
    unknown = [name for name in names if name not in known and name.removeprefix(MINUS) not in TESTS]
    needs_name = not start.startswith(ROOT) and word != NONE

    if unknown or needs_name and not names:
        return (f"must name groups or words, but {f'has {unknown[0]}' if unknown else 'has no name'}. Write each name "
            f"alone, or a group behind a minus to take it away. The names are {', '.join(known)}.")

    return None


# The groups that Git gives a file for each of the lists of names alone, by these definitions of the words.
def groups_of_names(definitions, lists):
    probes = [str(place) for place in range(len(lists))]
    found = names_by_git([*definitions, *(f"{ROOT}{probe} {' '.join(names)}" for probe, names in zip(probes, lists))],
        probes)
    return [found[probe] & TESTS.keys() for probe in probes]


# What the text of DATA says, also about the files. Raises ValueError on a line that breaks a rule or that Git leaves
# out.
def read_uses(text, files):
    numbered = [(number, line.split()) for number, line in enumerate(text.split("\n"), 1)]
    rows = [(number, parts) for number, parts in numbered if parts and not parts[0].startswith("#")]
    words = [start.removeprefix(DEFINITION) for _, (start, *_) in rows if start.startswith(DEFINITION)]

    for number, parts in rows:
        if problem := fault(parts, words):
            raise ValueError(f"Line {number}, {' '.join(parts)}, {problem}")

    found = names_by_git(text.split("\n"), files)
    definitions = [" ".join(parts) for _, parts in rows if parts[0].startswith(DEFINITION)]
    lines = [parts for _, parts in rows if not parts[0].startswith(DEFINITION)]
    of_words = groups_of_names(definitions, [[word] for word in words])
    of_lines = groups_of_names(definitions, [names for _, *names in lines])
    return Uses(definitions, dict(zip(words, of_words)),
        [Line(pattern, names, groups) for (pattern, *names), groups in zip(lines, of_lines)],
        {file: names & TESTS.keys() for file, names in found.items()})


# The paths that git printed for the arguments in the folder, each followed by a NUL character.
def paths(folder, *arguments):
    return git("-C", str(folder), *arguments).decode(ENCODING).split(NUL)[:-1]


# What DATA in the commit of the repo in the folder says, also about the files. Raises ValueError when the commit has no
# DATA that can be read, and CalledProcessError when git fails, as in a repo that lacks the commit.
def uses_at(folder, commit, files):
    if not paths(folder, "ls-tree", "--name-only", "-z", commit, DATA):
        raise ValueError(f"The commit {commit} has no {DATA}.")

    try:
        return read_uses(git("-C", str(folder), "show", f"{commit}:{DATA}").decode(ENCODING), files)
    except ValueError as error:
        raise ValueError(f"{DATA} of the commit {commit} cannot be read: {error}") from error


# The groups that need their tests for each file, after the merge commit in the repo of the folder, and the lines of
# DATA in that commit. A file that the merge changes against its first parent needs the groups that use it by DATA of
# either commit, and every other file those whose use of it differs between them. A moved file counts with its old and
# its new path. When DATA of a commit cannot be read, every group needs its tests for each changed file, with a warning.
# Raises CalledProcessError when git fails, as in a repo that lacks one of the commits.
def needed_groups(folder, merge):
    parent, merge = git("-C", str(folder), "rev-parse", f"{merge}^1", merge).decode(ENCODING).split()
    changed = {*paths(folder, "diff", "--name-only", "--no-renames", "-z", parent, merge)}
    files = sorted({*changed, *paths(folder, "ls-tree", "-r", "--name-only", "-z", merge)})

    try:
        old, new = uses_at(folder, parent, files), uses_at(folder, merge, files)
    except ValueError as error:
        print_warning(f"Every group uses every changed file. {error}")
        return {path: {*TESTS} if path in changed else set() for path in files}, []

    return {path: old.groups[path] | new.groups[path] if path in changed else old.groups[path] ^ new.groups[path]
        for path in files}, new.lines


# The files for which the group needs its tests, by what needed_groups returned, and the patterns of the lines for the
# group.
def files_and_patterns(group, needs, lines):
    return [path for path, groups in needs.items() if group in groups], [line.pattern for line in lines
        if group in line.groups]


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
    needs, lines = needed_groups(".", "HEAD")

    for group in TESTS:
        used, patterns = files_and_patterns(group, needs, lines)
        print(explanation(group, used, patterns))

        if not used:
            left_out.append(f"[{group}]")

    with open(os.environ["GITHUB_OUTPUT"], "a", encoding=ENCODING) as output:
        output.write(f"left-out={''.join(left_out)}\n")


# What DATA of the checkout in the working folder says about the tracked files. Fails when DATA is missing or cannot be
# read.
def uses_of_checkout():
    tracked = paths(".", "ls-files", "-z")

    try:
        return read_uses(Path(DATA).read_text(encoding=ENCODING), tracked)
    except FileNotFoundError:
        fail(f"{DATA} is missing. Take it from the base branch, and give each new file a line in it.")
    except ValueError as error:
        fail(f"{DATA} cannot be read: {error}")


# Deletes the files that the group does not use from the checkout in the working folder.
def remove(group):
    if os.environ.get("GITHUB_ACTIONS") != "true":
        fail("test_groups.py removes files only in a job of GitHub Actions.")

    groups = uses_of_checkout().groups
    unused = [path for path in groups if group not in groups[path]]
    git("--literal-pathspecs", "rm", "-q", "--pathspec-from-file=-", "--pathspec-file-nul",
        data=NUL.join(unused).encode(ENCODING))
    print(f"Removed {len(unused)} of {len(groups)} files, which the group {group} does not use according to {DATA}.")


# The rooted lines that cover each file, by their places among the lines.
def covering_lines(uses):
    markers = {f"line-{place}": place for place, line in enumerate(uses.lines) if line.is_rooted()}
    found = names_by_git([f"{uses.lines[place].pattern} {marker}" for marker, place in markers.items()], [*uses.groups])
    return {path: {markers[marker] for marker in names} for path, names in found.items()}


# Whether the files keep a rooted line and their groups without the line at the place.
def is_idle(place, uses, covering):
    files = [path for path, places in covering.items() if place in places]

    if any(len(covering[path]) == 1 for path in files):
        return False

    others = [str(line) for line in [*uses.lines[:place], *uses.lines[place + 1:]]]
    found = names_by_git([*uses.definitions, *others], files)
    return all(found[path] & TESTS.keys() == uses.groups[path] for path in files)


# The groups that no line names, neither itself nor by a word. The words in SETS do not count, because they stand for a
# new group too.
def unnamed_groups(uses):
    named = {name for line in uses.lines for name in line.names}
    return [group for group in TESTS if group not in named
        and not any(group in groups for word, groups in uses.words.items() if word in named and word not in SETS)]


# What to write for a file without a line of its own, with every group and word to choose from.
def choices(definitions):
    words = (definition.removeprefix(DEFINITION).partition(" ") for definition in definitions)
    nothing = "none of these tests, but the text checks read the file"
    return "\n".join(["Which tests use each file? Write a line with its path and their groups there, as in",
        f"/New.py desktop mac, or with {NONE} if no group uses it. For a whole folder, write /New/** and the groups",
        "that any file in it needs.",
        *(f"  {group}: {tests}" for group, tests in TESTS.items()),
        *(f"  {word}: {names or nothing}" for word, _, names in words)])


# Exits with 1 when a tracked file has no rooted line, a rooted line changes nothing, a file without a group has a line
# without a name, a word stands in no line, one of SETS has a group too few or too many, or no line names a group.
def check():
    uses = uses_of_checkout()
    covering = covering_lines(uses)
    places = {place for places in covering.values() for place in places}
    rooted = [place for place, line in enumerate(uses.lines) if line.is_rooted()]
    given = [*(definition.split()[1:] for definition in uses.definitions), *(line.names for line in uses.lines)]
    print(f"{len(uses.groups)} files checked against {len(uses.lines)} lines.")
    exit_if_any([
        report_any([path for path in covering if not covering[path]], f"files without a line in {DATA}",
            choices(uses.definitions)),
        report_any([str(uses.lines[place]) for place in rooted if place not in places],
            f"lines in {DATA} that cover no file",
            "Delete each, or correct it when its file has moved. A folder needs /** behind its path."),
        report_any([str(uses.lines[place]) for place in rooted if place in places and is_idle(place, uses, covering)],
            f"lines in {DATA} that change nothing", "Delete each, because other lines give its files the same groups. "
            f"{NONE} takes no group away, but a minus before a group does."),
        report_any([path for path, places in covering.items() if places and not uses.groups[path]
            and not any(uses.lines[place].names for place in places)],
            f"files without a group whose line in {DATA} has no name",
            f"Write the groups that use each file behind its path there, or {NONE} when none does."),
        report_any([word for word in uses.words if all(word not in names for names in given)],
            f"words in {DATA} that no line has", "Delete the definition of each."),
        report_any([f"{word}: {', '.join(sorted(SETS[word] ^ uses.words[word]))}" for word in SETS
            if uses.words.get(word, SETS[word]) != SETS[word]], f"words in {DATA} with groups missing or too many",
            "Add each group to the definition of its word there, or take it out."),
        report_any(unnamed_groups(uses), f"groups that no line in {DATA} names",
            "Write the name of each there behind the files that its tests use."),
    ])
    print(f"Every file has a line, each line that starts with {ROOT} and each word counts, and each group has files.")


# Runs the command, for the group if it takes one. Fails on the name of no group, which would use no file.
def main(command, *groups):
    if unknown := [group for group in groups if group not in TESTS]:
        fail(f"{', '.join(unknown)} is no group. The groups are {', '.join(TESTS)}.")

    {"check": check, "decide": decide, "remove": remove}[command](*groups)


if __name__ == "__main__":
    main(*sys.argv[1:])
