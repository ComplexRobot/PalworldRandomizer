# No carriage return and no UTF-8 byte order mark in any file of files.txt, the tracked files
# .gitattributes declares text, which .editorconfig must give end_of_line = lf and charset = utf-8.
# Reads both settings for each file from the .editorconfig files committed in HEAD with
# editorconfig_settings.py, and fails when either is missing or has any other value, the only ones
# the check supports. Prints the number of files checked and each file that breaks a rule, with
# its number of carriage returns.
import sys

from editorconfig_settings import CONFIG, choice, settings
from text_files import text_files

LINE_END = "end_of_line"
CHARSET = "charset"
SUPPORTED = {LINE_END: (choice("lf"), "lf"), CHARSET: (choice("utf-8"), "utf-8")}

files = text_files()
unsettled = settings(files, SUPPORTED)[1]
returns = []
marked = []
for path in files:
    with open(path, "rb") as file:
        data = file.read()
    count = data.count(b"\r")
    if count:
        returns.append(f"{path}: {count} carriage returns")
    if data.startswith(b"\xef\xbb\xbf"):
        marked.append(path)
print(f"{len(files)} text files checked.")
if unsettled:
    print(f"::error::{len(unsettled)} {LINE_END} and {CHARSET} settings in {CONFIG} that the check does not support")
    print("\n".join(unsettled))
if returns:
    print(f"::error::{len(returns)} files hold a carriage return")
    print("\n".join(returns))
if marked:
    print(f"::error::{len(marked)} files start with a byte order mark")
    print("\n".join(marked))
if unsettled or returns or marked:
    sys.exit(1)
print(f"Every text file has {LINE_END} = lf and {CHARSET} = utf-8, and none holds a carriage return or starts with a "
    "byte order mark.")
