# Every file this pull request changes that also exists at the base keeps its line-ending
# kind (CRLF, LF or mixed) and its UTF-8 byte order mark. New and deleted files pass, binary
# files are skipped. The base is the first parent of the merge commit the workflow checks
# out; fails when HEAD is not a merge commit. Reads the committed blobs, so the runner's
# checkout conversion plays no part.
import subprocess
import sys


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


def describe(name):
    data = git("cat-file", "blob", name)
    bom = "BOM" if data.startswith(b"\xef\xbb\xbf") else "no BOM"
    if b"\0" in data[:8000]:
        return "binary", bom
    crlf = data.count(b"\r\n")
    lf = data.count(b"\n") - crlf
    if crlf and lf:
        return "mixed", bom
    if crlf:
        return "CRLF", bom
    if lf:
        return "LF", bom
    return "none", bom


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
    print(f"{path}: {before[0]}, {before[1]} -> {after[0]}, {after[1]}")
    if "binary" in (before[0], after[0]):
        binary += 1
        continue
    if before[0] != "none" and before[0] != after[0]:
        problems.append(f"{path}: line endings {before[0]} at the base, {after[0]} in the merge result")
    if before[1] != after[1]:
        problems.append(f"{path}: {before[1]} at the base, {after[1]} in the merge result")
print(f"{len(base)} files at the base, {len(changed)} of them changed, {binary} of those binary and skipped.")
if problems:
    print(f"::error::{len(problems)} line-ending or byte order mark changes")
    print("\n".join(problems))
    sys.exit(1)
print("Every changed file keeps its line endings and its byte order mark.")
