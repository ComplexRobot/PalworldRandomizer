# Two rules, checked on the merge commit the workflow checks out. Every file this pull request
# changes that also exists at the base keeps its line-ending kind (CRLF, LF or mixed); new and
# deleted files pass. No text file in the merge result starts with a UTF-8 byte order mark,
# whether the pull request changed it or not. Binary files are skipped by both rules. The base is
# the first parent of the merge commit; fails when HEAD is not a merge commit. Reads the
# committed blobs, so the runner's checkout conversion plays no part.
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


def describe(name):
    data = git("cat-file", "blob", name)
    if is_binary(data):
        return "binary"
    crlf = data.count(b"\r\n")
    lf = data.count(b"\n") - crlf
    if crlf and lf:
        return "mixed"
    if crlf:
        return "CRLF"
    if lf:
        return "LF"
    return "none"


parents = subprocess.run(["git", "rev-parse", "-q", "--verify", "HEAD^2"], capture_output=True)
if parents.returncode != 0:
    print("::error::HEAD is not a merge commit, so the base of this pull request cannot be found")
    sys.exit(1)
base_commit = git("rev-parse", "HEAD^1").decode().strip()
print(f"Base branch tip: {base_commit}")
print(f"Merge result:    {git('rev-parse', 'HEAD').decode().strip()}")
base = blobs(base_commit)
head = blobs("HEAD")
if not base or not head:
    print(f"::error::{len(base)} files at the base and {len(head)} in the merge result")
    sys.exit(1)
changed = sorted(path for path in base if path in head and base[path] != head[path])
problems = []
binary = 0
for path in changed:
    before = describe(base[path])
    after = describe(head[path])
    print(f"{path}: {before} -> {after}")
    if "binary" in (before, after):
        binary += 1
        continue
    if before != "none" and before != after:
        problems.append(f"{path}: line endings {before} at the base, {after} in the merge result")
print(f"{len(base)} files at the base, {len(changed)} of them changed, {binary} of those binary and skipped.")
marked = []
checked = 0
for path in sorted(head):
    data = git("cat-file", "blob", head[path])
    if is_binary(data):
        continue
    checked += 1
    if data.startswith(BYTE_ORDER_MARK):
        marked.append(f"{path}: byte order mark")
print(f"{checked} text files in the merge result checked for a byte order mark, {len(marked)} have one.")
failed = False
if problems:
    print(f"::error::{len(problems)} line-ending changes")
    print("\n".join(problems))
    failed = True
if checked == 0:
    print("::error::No text file was checked for a byte order mark")
    failed = True
if marked:
    print(f"::error::{len(marked)} files start with a byte order mark")
    print("\n".join(marked))
    failed = True
if failed:
    sys.exit(1)
print("Every changed file keeps its line endings, and no file starts with a byte order mark.")
