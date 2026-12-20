# No tab, and leading spaces in multiples of the indent_size that .editorconfig gives the file, in every file of
# files.txt (the tracked files .gitattributes declares text) except C# and LICENSE. Reads indent_style and indent_size
# for each of those files from the .editorconfig files committed in HEAD with editorconfig_settings.py, and fails when
# indent_style is not space or indent_size is not a whole number above zero, either of them missing included. In a
# TypeScript documentation comment that spans several lines and whose opening slash starts its line at a multiple of
# that indent_size, each further line may instead start with a star one column right of that slash. The TypeScript
# parser that PalworldRandomizer.DomRenderer locks in its package-lock.json finds those comments, so a star in a
# string, a template literal, an ordinary comment or an expression gains nothing. Needs Node.js and the EditorConfig
# package from PyPI. Fails when files.txt lists no text file or no TypeScript file, when Node.js is missing, and when
# the parser fails, leaves a file out or finds a syntax error.
import json
import shutil
import subprocess
import sys

from editorconfig_settings import CONFIG, choice, count, settings
from text_files import text_files

RENDERER = "PalworldRandomizer.DomRenderer"
COMMENT_READER = [f"{RENDERER}/node_modules/jiti/lib/jiti-cli.mjs", f"{RENDERER}/Lint/DocumentationComments.ts"]
NODE_MISSING = (f"The indentation check reads TypeScript with the TypeScript parser of {RENDERER}, which runs on "
    "Node.js, and found node or npm missing from the PATH. Install Node.js, which comes with npm, from "
    "https://nodejs.org/ and run the check again.")
INDENTATION = {"indent_style": (choice("space"), "space"), "indent_size": (count, "a whole number above zero")}


def fail(message):
    print(f"::error::{message}")
    sys.exit(1)


# Installs the packages the renderer locks and has the parser read the TypeScript files at the paths. Returns what it
# found in each file, by path.
def documentation_comments(paths):
    node = shutil.which("node")
    npm = shutil.which("npm")
    if node is None or npm is None:
        fail(NODE_MISSING)
    subprocess.run([npm, "ci", "--ignore-scripts", "--no-audit", "--no-fund"], cwd=RENDERER, check=True)
    reader = subprocess.run([node, *COMMENT_READER], input="\n".join(paths), capture_output=True, text=True,
        encoding="utf-8")
    if reader.returncode:
        print(reader.stderr)
        fail(f"The TypeScript parser exited with code {reader.returncode}")
    found = {result["Path"]: result for result in json.loads(reader.stdout)}
    if sorted(found) != sorted(paths):
        fail(f"The TypeScript parser returned results for {sorted(found)}, not for {sorted(paths)}")
    return found


# The lines of a TypeScript file that may start with a star one column right of a multiple of step spaces, by number,
# with that count of spaces: the lines after the first of each documentation comment whose opening slash starts its
# line at a multiple of step. Fails when the file's lines do not hold a comment where the parser found one.
def star_lines(path, lines, found, step):
    allowed = {}
    for comment in found["Comments"]:
        start, column, end = comment["Line"], comment["Column"], comment["EndLine"]
        if not start < end <= len(lines) or lines[start - 1][column:column + 3] != "/**" or "*/" not in lines[end - 1]:
            fail(f"{path}:{start}: the TypeScript parser found a documentation comment the file does not hold there")
        if lines[start - 1][:column] == " " * column and column % step == 0:
            allowed.update((number, column + 1) for number in range(start + 1, end + 1))
    return allowed


files = [path for path in text_files() if not path.lower().endswith(".cs") and path != "LICENSE"]
if not files:
    fail("files.txt lists no text file to check")
typescript = [path for path in files if path.endswith(".ts")]
if not typescript:
    fail("files.txt lists no TypeScript file to check")
comments = documentation_comments(typescript)
sizes, unsettled = settings(files, INDENTATION)
problems = []
for path in sizes:
    step = sizes[path]["indent_size"]
    with open(path, encoding="utf-8") as file:
        lines = file.read().split("\n")
    found = comments.get(path, {"Comments": [], "Errors": []})
    problems += [f"{path}:{error['Line']}: syntax error: {error['Message']}" for error in found["Errors"]]
    allowed = star_lines(path, lines, found, step)
    for number, line in enumerate(lines, 1):
        if "\t" in line:
            problems.append(f"{path}:{number}: tab character: {line!r}")
        spaces = len(line) - len(line.lstrip(" "))
        if spaces % step and not (allowed.get(number) == spaces and line[spaces:spaces + 1] == "*"):
            problems.append(f"{path}:{number}: {spaces} leading spaces: {line!r}")
print(f"{len(files)} text files checked, {len(typescript)} of them TypeScript.")
if unsettled:
    print(f"::error::{len(unsettled)} indentation settings in {CONFIG} that the check does not support")
    print("\n".join(unsettled))
if problems:
    print(f"::error::{len(problems)} indentation problems")
    print("\n".join(problems))
if unsettled or problems:
    sys.exit(1)
print("No tab, and every indentation is a multiple of the indent_size of its file, or a documentation star one column "
    "right of its comment's opening slash.")
