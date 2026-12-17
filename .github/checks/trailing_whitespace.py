# No line ending in a space or tab in any file of files.txt, the tracked files .gitattributes
# declares text. Reads trim_trailing_whitespace for each file's own path from the .editorconfig
# files in its folder and each folder above it, up to the repository root or the first one with
# root = true; a nearer file and a later section win. A file is checked when the value is true
# and skipped when it is false. Fails on an empty file list, on a file whose value is missing or
# anything else, and on a section glob with [ ], { } or a backslash, which this script does not
# read. Prints the number of files read and checked and each line or file that breaks a rule.
import functools
import os
import re
import sys

PROPERTY = "trim_trailing_whitespace"
UNSUPPORTED = "[]{}\\"
WILDCARDS = {"**": ".*", "*": "[^/]*", "?": "[^/]"}


# The regular expression for a section glob, matched against a path relative to the folder of its
# .editorconfig. A glob without a slash matches the file name in any folder.
def glob_pattern(glob, location):
    if any(character in UNSUPPORTED for character in glob):
        print(f"::error::{location}: section glob [{glob}] holds [ ], {{ }} or a backslash, which this check"
            " does not read")
        sys.exit(1)
    prefix = "" if "/" in glob else "(?:.*/)?"
    parts = re.split(r"(\*\*|\*|\?)", glob.removeprefix("/"))
    return re.compile(prefix + "".join(WILDCARDS.get(part, re.escape(part)) for part in parts))


# Whether the .editorconfig at path declares root = true, and its sections in file order, each a
# pattern and the properties under it, with names and values in lower case.
@functools.cache
def read_config(path):
    root = False
    sections = []
    with open(path, encoding="utf-8") as file:
        for number, line in enumerate(file.read().split("\n"), 1):
            line = line.strip()
            if line.startswith("[") and line.endswith("]"):
                sections.append((glob_pattern(line[1:-1], f"{path}:{number}"), {}))
            elif "=" in line and not line.startswith(("#", ";")):
                name, value = (part.strip().lower() for part in line.split("=", 1))
                if sections:
                    sections[-1][1][name] = value
                elif name == "root":
                    root = value == "true"
    return root, sections


# The trim_trailing_whitespace value the .editorconfig files give path, or None when none does.
def trim_setting(path):
    configs = []
    folder = os.path.dirname(path)
    while True:
        config = os.path.join(folder, ".editorconfig")
        if os.path.isfile(config):
            configs.append((folder, config))
            if read_config(config)[0]:
                break
        if not folder:
            break
        folder = os.path.dirname(folder)
    value = None
    for folder, config in reversed(configs):
        relative = path[len(folder) + 1:] if folder else path
        for pattern, properties in read_config(config)[1]:
            if PROPERTY in properties and pattern.fullmatch(relative):
                value = properties[PROPERTY]
    return value


with open(os.path.join(os.environ["RUNNER_TEMP"], "files.txt"), encoding="utf-8") as list_file:
    files = [line.strip() for line in list_file]
if not files:
    print("::error::files.txt lists no text file")
    sys.exit(1)
unsettled = []
trailing = []
checked = 0
for path in files:
    value = trim_setting(path)
    if value == "false":
        continue
    if value != "true":
        unsettled.append(f"{path}: {PROPERTY} is {'missing' if value is None else repr(value)}")
        continue
    checked += 1
    with open(path, encoding="utf-8") as file:
        for number, line in enumerate(file.read().split("\n"), 1):
            if line.endswith((" ", "\t")):
                trailing.append(f"{path}:{number}: ends in a space or tab: {line!r}")
print(f"{len(files)} text files read, {checked} checked with {PROPERTY} = true.")
if unsettled:
    print(f"::error::{len(unsettled)} text files have no {PROPERTY} value of true or false in .editorconfig")
    print("\n".join(unsettled))
if trailing:
    print(f"::error::{len(trailing)} lines end in a space or tab in text files")
    print("\n".join(trailing))
if unsettled or trailing:
    sys.exit(1)
print(f"No line ends in a space or tab in any text file with {PROPERTY} = true.")
