# Usage: python -B .github/checks/editorconfig_cases.py <check>, where <check> is format, line-length, indentation,
# line-endings or trailing-whitespace, in the check's job after the tracked text files are listed and with the
# EditorConfig package from PyPI on the PYTHONPATH. Runs the check on the clean tree and once for each of its cases in
# CASES, each planted alone, committed, since the checks read the settings committed in HEAD, and undone with git reset
# --hard before the next. Each check has a case for a setting it reads left out of .editorconfig, a case for a value it
# does not support, a case for a changed value and a case for a file that breaks the value .editorconfig declares. A
# case that must pass exits 0, and a case that must fail exits nonzero, and each prints each of its lines exactly once.
# Prints each run's output and each case that did not end as it must, and exits 1 when there was one.
import subprocess
import sys

from editorconfig_settings import CONFIG, git

MARKDOWN = "AGENTS.md"
CSHARP_FILE = ".github/checks/csharp-rules/BlankLines.cs"
WORKFLOW = ".github/workflows/tests.yml"
NPM_LOCKFILE = "PalworldRandomizer.DomRenderer/package-lock.json"
INDENTED = [CSHARP_FILE, "PalworldRandomizer.DomRenderer/Lint/BlankLineRule.ts", "global.json",
    "PalworldRandomizer.Core/Metadata/Languages.yml", "PalworldRandomizer.Avalonia/App.axaml",
    ".github/checks/prose.py", ".github/checks/format.sh", MARKDOWN]
TAB_LINE = "\tindented"
INDENTATION_PASSED = ("No tab in a file whose indent_style is space, and outside C# every indentation is a multiple of "
    "the indent_size of its file, or a documentation star one column right of its comment's opening slash.")
CSHARP_NEWLINE = "# New line preferences\ninsert_final_newline = false\n"
COMMITTER = ["-c", "user.name=EditorConfig cases", "-c", "user.email=editorconfig-cases@example.invalid"]
CHECKS = {
    "format": ["bash", ".github/checks/format.sh"],
    "line-length": [sys.executable, "-B", ".github/checks/line_length.py"],
    "indentation": [sys.executable, "-B", ".github/checks/indentation.py"],
    "line-endings": [sys.executable, "-B", ".github/checks/line_endings.py"],
    "trailing-whitespace": [sys.executable, "-B", ".github/checks/trailing_whitespace.py"],
}


def read(path):
    with open(path, encoding="utf-8", newline="") as file:
        return file.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(text)


# A planting that replaces the one place of old in the file at the path with new.
def replace(path, old, new):
    def plant():
        text = read(path)
        if text.count(old) != 1:
            raise ValueError(f"{path} holds {old!r} {text.count(old)} times, not once")
        write(path, text.replace(old, new))
    return plant


# A planting that adds the text to the end of the file at the path.
def append(path, text):
    return lambda: write(path, read(path) + text)


# A planting that adds the line to the end of each file at the paths, after a line break where a file ends without one.
def append_line(paths, line):
    def plant():
        for path in paths:
            write(path, read(path).removesuffix("\n") + f"\n{line}\n")
    return plant


# The number that append_line gives the line it adds to the file at the path.
def appended_line(path):
    return read(path).removesuffix("\n").count("\n") + 2


# A planting that puts the text before the start of the file at the path.
def prepend(path, text):
    return lambda: write(path, text + read(path))


# The number that a line added to the end of the file at the path gets.
def next_line(path):
    return read(path).count("\n") + 1


# The line that the check line_length.py prints for the line of the file at the path, by number, with the limit.
def long_line(path, number, line, limit):
    return f"{path}:{number}: {len(line)} characters, over {limit}: {line.strip()}"


# The line that the check line_length.py prints for the first line of the file at the path over the limit.
def first_long_line(path, limit):
    number, line = next((number, line) for number, line in enumerate(read(path).split("\n"), 1) if len(line) > limit)
    return long_line(path, number, line, limit)


# The line that the check indentation.py prints for the first line of the file at the path whose leading spaces are
# no multiple of the size.
def first_misindented_line(path, size):
    for number, line in enumerate(read(path).split("\n"), 1):
        spaces = len(line) - len(line.lstrip(" "))
        if spaces % size:
            return f"{path}:{number}: {spaces} leading spaces: {line!r}"
    raise ValueError(f"every line of {path} starts with a multiple of {size} spaces")


# The cases of the check: each has its name, whether it must pass, its planting or None for the clean tree, and the
# lines it must print once each.
def cases(check):
    if check == "format":
        changed = "::error::dotnet format changed the tracked C# files above."
        return [
            ("Clean tree", True, None, ["Every C# file has a value for indent_style, indent_size, end_of_line, "
                "charset, insert_final_newline, dotnet_style_operator_placement_when_wrapping, "
                "roslynator_binary_operator_new_line, dotnet_remove_unnecessary_suppression_exclusions that its "
                "checks support."]),
            ("insert_final_newline left out for C# files", False,
                replace(CONFIG, CSHARP_NEWLINE, "# New line preferences\n"),
                [f"{CSHARP_FILE}: insert_final_newline is missing, not true or false"]),
            ("indent_style spaces", False, replace(CONFIG, "indent_style = space\n", "indent_style = spaces\n"),
                [f"{CSHARP_FILE}: indent_style is 'spaces', not space or tab"]),
            ("roslynator_binary_operator_new_line after", False,
                replace(CONFIG, "roslynator_binary_operator_new_line = before\n",
                    "roslynator_binary_operator_new_line = after\n"),
                [f"{CSHARP_FILE}: roslynator_binary_operator_new_line is 'after', not before"]),
            ("insert_final_newline true for C# files", False,
                replace(CONFIG, CSHARP_NEWLINE, CSHARP_NEWLINE.replace("false", "true")), [changed]),
            ("A C# file that ends in a newline", False, append(CSHARP_FILE, "\n"), [changed]),
        ]
    if check == "line-length":
        return [
            ("Clean tree", True, None, ["No line longer than the max_line_length of its file in any text file, and "
                f"only {NPM_LOCKFILE} may have off."]),
            ("max_line_length left out", False, replace(CONFIG, "max_line_length = 120\n", ""),
                [f"{MARKDOWN}: max_line_length is missing, not off or a whole number above zero"]),
            ("max_line_length wide", False, replace(CONFIG, "max_line_length = 120\n", "max_line_length = wide\n"),
                [f"{MARKDOWN}: max_line_length is 'wide', not off or a whole number above zero"]),
            ("max_line_length off for another file", False, append(CONFIG, f"\n[{MARKDOWN}]\nmax_line_length = off\n"),
                [f"{MARKDOWN}: max_line_length is off, which only {NPM_LOCKFILE} may have"]),
            ("max_line_length 20 for one file", False, append(CONFIG, "\n[global.json]\nmax_line_length = 20\n"),
                [first_long_line("global.json", 20)]),
            ("A line of 121 characters", False, append(MARKDOWN, "x" * 121 + "\n"),
                [long_line(MARKDOWN, next_line(MARKDOWN), "x" * 121, 120)]),
        ]
    if check == "indentation":
        return [
            ("Clean tree", True, None, [INDENTATION_PASSED]),
            ("indent_size left out", False, replace(CONFIG, "indent_size = 4\n", ""),
                [f"{MARKDOWN}: indent_size is missing, not a whole number above zero"]),
            ("indent_style tab", False, replace(CONFIG, "indent_style = space\n", "indent_style = tab\n"),
                [f"{MARKDOWN}: indent_style is 'tab', not space or unset"]),
            ("indent_size 4 for the workflow files", False, replace(CONFIG, "indent_size = 2\n", "indent_size = 4\n"),
                [first_misindented_line(WORKFLOW, 4)]),
            ("A line indented by two spaces", False, append(MARKDOWN, "  two spaces\n"),
                [f"{MARKDOWN}:{next_line(MARKDOWN)}: 2 leading spaces: '  two spaces'"]),
            *[(f"A line indented by a tab in {path}", False, append_line([path], TAB_LINE),
                [f"{path}:{appended_line(path)}: tab character: {TAB_LINE!r}"]) for path in INDENTED],
            ("Lines indented by four spaces", True, append_line(INDENTED, "    indented"), [INDENTATION_PASSED]),
            ("A line indented by a tab in LICENSE, whose indent_style is unset", True,
                append_line(["LICENSE"], TAB_LINE), [INDENTATION_PASSED]),
        ]
    if check == "line-endings":
        return [
            ("Clean tree", True, None, ["Every text file has end_of_line = lf and charset = utf-8, and none holds a "
                "carriage return or starts with a byte order mark."]),
            ("end_of_line left out", False, replace(CONFIG, "end_of_line = lf\n", ""),
                [f"{MARKDOWN}: end_of_line is missing, not lf"]),
            ("end_of_line crlf", False, replace(CONFIG, "end_of_line = lf\n", "end_of_line = crlf\n"),
                [f"{MARKDOWN}: end_of_line is 'crlf', not lf"]),
            ("charset left out", False, replace(CONFIG, "charset = utf-8\n", ""),
                [f"{MARKDOWN}: charset is missing, not utf-8"]),
            ("charset utf-8-bom", False, replace(CONFIG, "charset = utf-8\n", "charset = utf-8-bom\n"),
                [f"{MARKDOWN}: charset is 'utf-8-bom', not utf-8"]),
            ("A carriage return", False, append(MARKDOWN, "line\r\n"), [f"{MARKDOWN}: 1 carriage returns"]),
            ("A byte order mark", False, prepend(MARKDOWN, "\ufeff"), [MARKDOWN]),
        ]
    return [
        ("Clean tree", True, None,
            ["trim_trailing_whitespace is true for every text file, and no line ends in a space or tab."]),
        ("trim_trailing_whitespace left out", False, replace(CONFIG, "trim_trailing_whitespace = true\n", ""),
            [f"{MARKDOWN}: trim_trailing_whitespace is missing, not true"]),
        ("trim_trailing_whitespace false", False,
            replace(CONFIG, "trim_trailing_whitespace = true\n", "trim_trailing_whitespace = false\n"),
            [f"{MARKDOWN}: trim_trailing_whitespace is 'false', not true"]),
        ("A line that ends in a space", False, append(MARKDOWN, "ends in a space \n"),
            [f"{MARKDOWN}:{next_line(MARKDOWN)}: ends in a space or tab: 'ends in a space '"]),
    ]


# Plants the case, commits it, runs the check and undoes the case. Gives what did not end as it must.
def run_case(check, base, name, passes, plant, lines):
    failures = []
    if plant:
        plant()
        if not git("status", "--porcelain", "--untracked-files=no"):
            failures.append(f"{name}: planting the case changed nothing")
        git(*COMMITTER, "commit", "-q", "-a", "-m", name)
    run = subprocess.run(CHECKS[check], capture_output=True, text=True, encoding="utf-8")
    git("reset", "-q", "--hard", base)
    print(f"::group::{name}")
    print(run.stdout + run.stderr)
    print("::endgroup::")
    print(f"{name}: the check exited {run.returncode}")
    if passes and run.returncode:
        failures.append(f"{name}: the check exited {run.returncode}, not 0")
    if not passes and not run.returncode:
        failures.append(f"{name}: the check exited 0, not nonzero")
    printed = (run.stdout + run.stderr).split("\n")
    counts = {line: printed.count(line) for line in lines}
    failures += [f"{name}: {count} lines read {line!r}, not 1" for line, count in counts.items() if count != 1]
    return failures


check = sys.argv[1]
if check not in CHECKS:
    print(f"::error::{check} is none of {', '.join(CHECKS)}")
    sys.exit(1)
base = git("rev-parse", "HEAD").decode("utf-8").strip()
failures = [failure for case in cases(check) for failure in run_case(check, base, *case)]
if failures:
    print(f"::error::{len(failures)} cases of the check {check} did not end as they must")
    print("\n".join(failures))
    sys.exit(1)
print(f"Every case of the check {check} passed or failed as it must, with each of its lines once.")
