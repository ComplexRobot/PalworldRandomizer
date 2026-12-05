# Two rules, checked on every text file in the commit the workflow checks out, new files
# included. No file holds a carriage return, whether in CRLF line endings, in a file that mixes
# CRLF and LF, or alone. No file starts with a UTF-8 byte order mark. Binary files (a NUL byte
# in the first 8000 bytes) are skipped. Prints the number of text files checked and each file
# that breaks a rule, with the number of its lines (split at LF) that hold a carriage return;
# fails when any file breaks a rule or when no text file was checked. Reads the committed
# blobs, so the runner's checkout conversion plays no part.
import subprocess
import sys

BYTE_ORDER_MARK = b"\xef\xbb\xbf"


def git(*arguments):
    return subprocess.run(["git", *arguments], capture_output=True, check=True).stdout


def blobs(revision):
    entries = {}
    for record in git("ls-tree", "-r", "-z", revision).split(b"\0"):
        if record:
            meta, path = record.split(b"\t", 1)
            _, kind, name = meta.split()
            if kind == b"blob":
                entries[path.decode("utf-8")] = name.decode()
    return entries


def is_binary(data):
    return b"\0" in data[:8000]


def carriage_returns(data):
    crlf = data.count(b"\r\n")
    lone = data.count(b"\r") - crlf
    lf = data.count(b"\n") - crlf
    if lone:
        kind = "CR"
    elif lf:
        kind = "mixed line endings"
    else:
        kind = "CRLF line endings"
    lines = sum(1 for line in data.split(b"\n") if b"\r" in line)
    return f"{kind} ({lines} lines)"


print(f"Commit checked: {git('rev-parse', 'HEAD').decode().strip()}")
head = blobs("HEAD")
returns = []
marked = []
checked = 0
for path in sorted(head):
    data = git("cat-file", "blob", head[path])
    if is_binary(data):
        continue
    checked += 1
    if b"\r" in data:
        returns.append(f"{path}: {carriage_returns(data)}")
    if data.startswith(BYTE_ORDER_MARK):
        marked.append(f"{path}: byte order mark")
print(f"{checked} text files checked of {len(head)} files.")
failed = False
if checked == 0:
    print("::error::No text file was checked")
    failed = True
if returns:
    print(f"::error::{len(returns)} files hold a carriage return")
    print("\n".join(returns))
    failed = True
if marked:
    print(f"::error::{len(marked)} files start with a byte order mark")
    print("\n".join(marked))
    failed = True
if failed:
    sys.exit(1)
print("No text file holds a carriage return or starts with a byte order mark.")
