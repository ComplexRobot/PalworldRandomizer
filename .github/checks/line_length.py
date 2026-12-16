# No line over 120 characters in any file of files.txt, the tracked files .gitattributes declares text, except the
# npm lockfile that npm writes for the TypeScript renderer. Fails when that lockfile is not in the list, so the
# exception cannot outlive the file.
import os
import sys

LIMIT = 120
NPM_LOCKFILE = "PalworldRandomizer.DomRenderer/package-lock.json"

with open(os.path.join(os.environ["RUNNER_TEMP"], "files.txt"), encoding="utf-8") as list_file:
    files = [line.strip() for line in list_file]
long_lines = []
for path in files:
    if path == NPM_LOCKFILE:
        continue
    with open(path, encoding="utf-8") as source:
        for number, line in enumerate(source.read().split("\n"), 1):
            if len(line) <= LIMIT:
                continue
            long_lines.append(f"{path}:{number}: {len(line)} characters: {line.strip()}")
print(f"{len(files)} text files checked, {NPM_LOCKFILE} left out.")
failed = False
if NPM_LOCKFILE not in files:
    print(f"::error::{NPM_LOCKFILE}, the one file left out, is not a tracked text file")
    failed = True
if long_lines:
    print(f"::error::{len(long_lines)} lines over {LIMIT} characters in text files")
    print("\n".join(long_lines))
    failed = True
if failed:
    sys.exit(1)
print(f"No line over {LIMIT} characters in any text file but {NPM_LOCKFILE}.")
