# No line longer than the max_line_length that .editorconfig gives the file in any file of files.txt, the tracked files
# .gitattributes declares text. Reads max_line_length for each of them from the .editorconfig files committed in HEAD
# with editorconfig_settings.py, and fails when it is missing or neither off nor a whole number above zero. Only the
# npm lockfile that npm writes for the TypeScript renderer may have off, which leaves it unchecked. Fails when that
# lockfile is not in the list, so the exception cannot outlive the file.
import sys

from editorconfig_settings import CONFIG, count, settings
from text_files import text_files

PROPERTY = "max_line_length"
OFF = "off"
NPM_LOCKFILE = "PalworldRandomizer.DomRenderer/package-lock.json"


# Reads max_line_length: gives off, the length as a number, or None for any other value.
def line_length(value):
    return OFF if value == OFF else count(value)


files = text_files()
limits, unsettled = settings(files, {PROPERTY: (line_length, f"{OFF} or a whole number above zero")})
long_lines = []
for path in limits:
    limit = limits[path][PROPERTY]
    if limit == OFF:
        if path != NPM_LOCKFILE:
            unsettled.append(f"{path}: {PROPERTY} is {OFF}, which only {NPM_LOCKFILE} may have")
        continue
    with open(path, encoding="utf-8") as source:
        for number, line in enumerate(source.read().split("\n"), 1):
            if len(line) <= limit:
                continue
            long_lines.append(f"{path}:{number}: {len(line)} characters, over {limit}: {line.strip()}")
print(f"{len(files)} text files checked.")
failed = False
if NPM_LOCKFILE not in files:
    print(f"::error::{NPM_LOCKFILE}, the one file that may have {PROPERTY} = {OFF}, is not a tracked text file")
    failed = True
if unsettled:
    print(f"::error::{len(unsettled)} {PROPERTY} settings in {CONFIG} that the check does not support")
    print("\n".join(unsettled))
    failed = True
if long_lines:
    print(f"::error::{len(long_lines)} lines longer than the {PROPERTY} of their file in text files")
    print("\n".join(long_lines))
    failed = True
if failed:
    sys.exit(1)
print(f"No line longer than the {PROPERTY} of its file in any text file, and only {NPM_LOCKFILE} may have {OFF}.")
