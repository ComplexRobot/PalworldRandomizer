# Every file in the commit HEAD names (on a pull request, the merge result actions/checkout
# checked out) is covered by a line in .gitattributes that declares it either text with LF line
# endings (text: set, eol: lf) or binary (text: unset). Asks git for the text and eol attributes
# of each file with `git check-attr --source HEAD`, which reads the .gitattributes files from
# that commit, so edits to the working tree play no part. Also fails when .gitattributes is
# missing or has a catch-all pattern (`*`, `**` or `*.*`), when the commit holds a JavaScript
# file in PalworldRandomizer.DomRenderer/, whose build compiles its JavaScript from TypeScript, and
# when it holds a TypeScript file (.ts, .d.ts, .mts, .cts or .tsx) outside PalworldRandomizer.DomRenderer/.
# Prints the number of files checked, how many are text and binary, and each file that breaks the
# rule.
import subprocess
import sys

CATCH_ALL = {"*", "**", "*.*"}
RENDERER = "PalworldRandomizer.DomRenderer/"
JAVASCRIPT = (".js", ".mjs", ".cjs")
TYPESCRIPT = (".ts", ".mts", ".cts", ".tsx")

# The field of an entry of git ls-tree that holds its type, and the type of the entry of a submodule.
TYPE_FIELD = 1
SUBMODULE_TYPE = "commit"


def git(*arguments, data=None):
    return subprocess.run(["git", *arguments], input=data, capture_output=True, check=True).stdout


def attributes(paths):
    output = git("check-attr", "--source", "HEAD", "-z", "--stdin", "text", "eol", data="\0".join(paths).encode())
    fields = output.decode("utf-8").split("\0")
    found = {path: {} for path in paths}
    for index in range(0, len(fields) - 2, 3):
        path, name, value = fields[index:index + 3]
        found[path][name] = value
    return found


def problem(found):
    text = found["text"]
    eol = found["eol"]
    if text == "unset":
        return None
    if text == "set":
        return None if eol == "lf" else f"declared text without eol=lf (eol: {eol})"
    if text == "unspecified":
        return "no line in .gitattributes covers this file"
    if text == "auto":
        return "declared text=auto, not text eol=lf or binary"
    return f"text attribute has the value {text}"


def catch_alls():
    try:
        lines = git("show", "HEAD:.gitattributes").decode("utf-8").split("\n")
    except subprocess.CalledProcessError:
        return [".gitattributes: missing"]
    found = []
    for number, line in enumerate(lines, 1):
        tokens = line.split()
        if not tokens or tokens[0].startswith("#"):
            continue
        if tokens[0] in CATCH_ALL:
            found.append(f".gitattributes:{number}: catch-all pattern {tokens[0]}")
    return found


# Each entry of the tree as its mode, type and object, then a tab and its path. The entry of a submodule has the
# type commit and is no file, so it is left out.
entries = [entry.split("\t", 1) for entry in git("ls-tree", "-r", "-z", "HEAD").decode("utf-8").split("\0") if entry]
paths = [path for details, path in entries if details.split()[TYPE_FIELD] != SUBMODULE_TYPE]
found = attributes(paths)
offenders = []
text = 0
binary = 0
for path in paths:
    wrong = problem(found[path])
    if wrong:
        offenders.append(f"{path}: {wrong}")
    elif found[path]["text"] == "set":
        text += 1
    else:
        binary += 1
print(f"{len(paths)} files checked: {text} declared text, {binary} declared binary.")
renderer_files = [path for path in paths if path.startswith(RENDERER)]
javascript = [path for path in renderer_files if path.lower().endswith(JAVASCRIPT)]
print(f"{len(renderer_files)} files of {RENDERER} checked for JavaScript.")
other_files = [path for path in paths if not path.startswith(RENDERER)]
typescript = [path for path in other_files if path.lower().endswith(TYPESCRIPT)]
print(f"{len(other_files)} files outside {RENDERER} checked for TypeScript.")
failed = False
if javascript:
    print(f"::error::{len(javascript)} JavaScript files in {RENDERER}, which compiles its JavaScript from TypeScript")
    print("\n".join(javascript))
    failed = True
if typescript:
    print(f"::error::{len(typescript)} TypeScript files outside {RENDERER}, the one project that compiles TypeScript")
    print("\n".join(f"{path}: TypeScript outside {RENDERER}, where TypeScript belongs" for path in typescript))
    failed = True
patterns = catch_alls()
if patterns:
    print("::error::.gitattributes must name each file type, with no catch-all line")
    print("\n".join(patterns))
    failed = True
if offenders:
    print(f"::error::{len(offenders)} files are not declared text eol=lf or binary")
    print("\n".join(offenders))
    print("Add a line for that file type to .gitattributes: `*.ext text eol=lf` or `*.ext binary`, "
        "or the exact name for a file without an extension.")
    failed = True
if failed:
    sys.exit(1)
print(f"Every file is declared text eol=lf or binary by its own line in .gitattributes, and {RENDERER} holds no "
    "JavaScript.")
print(f"No TypeScript file lies outside {RENDERER}.")
