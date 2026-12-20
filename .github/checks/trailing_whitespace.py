# No line ending in a space or tab in any file of files.txt, the tracked files .gitattributes
# declares text, and trim_trailing_whitespace = true for every one of them in .editorconfig.
# Reads the files and the .editorconfig files as committed in HEAD (on a pull request, the merge
# result actions/checkout checked out), not the working tree, the settings with
# editorconfig_settings.py, so nested files and every section form count. A value that is missing
# or anything but true fails, so no section can switch the rule off. Also fails when files.txt is
# empty, when HEAD has no .editorconfig at the top or when the library cannot read one. Prints the
# number of files checked and each file or line that breaks a rule.
import sys

from editorconfig_settings import CONFIG, choice, committed, settings
from text_files import text_files

PROPERTY = "trim_trailing_whitespace"

files = text_files()
if not files:
    print("::error::files.txt lists no text file")
    sys.exit(1)
unsettled = settings(files, {PROPERTY: (choice("true"), "true")})[1]
trailing = []
for path, data in committed(files).items():
    for number, line in enumerate(data.decode("utf-8").split("\n"), 1):
        if line.endswith((" ", "\t")):
            trailing.append(f"{path}:{number}: ends in a space or tab: {line!r}")
print(f"{len(files)} text files checked.")
if unsettled:
    print(f"::error::{len(unsettled)} text files do not have {PROPERTY} = true in {CONFIG}")
    print("\n".join(unsettled))
if trailing:
    print(f"::error::{len(trailing)} lines end in a space or tab in text files")
    print("\n".join(trailing))
if unsettled or trailing:
    sys.exit(1)
print(f"{PROPERTY} is true for every text file, and no line ends in a space or tab.")
