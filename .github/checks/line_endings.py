# No carriage return and no UTF-8 byte order mark in any file of files.txt, the tracked files
# .gitattributes declares text. Prints the number of files checked and each file that breaks a
# rule, with its number of carriage returns.
import os
import sys

with open(os.path.join(os.environ["RUNNER_TEMP"], "files.txt"), encoding="utf-8") as list_file:
    files = [line.strip() for line in list_file]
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
if returns:
    print(f"::error::{len(returns)} files hold a carriage return")
    print("\n".join(returns))
if marked:
    print(f"::error::{len(marked)} files start with a byte order mark")
    print("\n".join(marked))
if returns or marked:
    sys.exit(1)
print("No text file holds a carriage return or starts with a byte order mark.")
