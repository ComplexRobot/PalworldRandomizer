# Counts the distinct warnings in an MSBuild log by ID and lists each one with its file and line.
import collections
import re
import sys

pattern = re.compile(r"([^\s>]+\.cs)\((\d+),\d+\): (warning|error) (\w+)")
seen = set()
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    match = pattern.search(line)
    if match:
        seen.add((match.group(4), match.group(3), match.group(1).replace("\\", "/"), int(match.group(2))))
counts = collections.Counter(item[0] for item in seen)
for key in sorted(seen):
    print(*key)
print("Counts:", dict(sorted(counts.items())))
