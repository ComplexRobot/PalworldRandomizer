# No line over 120 characters in any tracked C# file, with no exception.
import os
import sys

LIMIT = 120

with open(os.path.join(os.environ["RUNNER_TEMP"], "files.txt"), encoding="utf-8") as list_file:
    files = [line.strip() for line in list_file if line.strip().endswith(".cs")]
long_lines = []
for path in files:
    with open(path, encoding="utf-8-sig") as source:
        for number, line in enumerate(source.read().split("\n"), 1):
            if len(line) <= LIMIT:
                continue
            long_lines.append(f"{path}:{number}: {len(line)} characters: {line.strip()}")
print(f"{len(files)} C# files checked.")
if long_lines:
    print(f"::error::{len(long_lines)} C# lines over {LIMIT} characters")
    print("\n".join(long_lines))
    sys.exit(1)
print(f"No C# line over {LIMIT} characters.")
