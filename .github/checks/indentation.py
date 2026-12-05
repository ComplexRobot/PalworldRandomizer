# No tab, and leading spaces in multiples of four, in every tracked text file that is
# neither C# nor XAML. LICENSE and the workflow files under .github/workflows/ are left out.
# The workflow files use two-space YAML indentation.
import os
import sys

with open(os.path.join(os.environ["RUNNER_TEMP"], "files.txt"), encoding="utf-8") as list_file:
    files = [line.strip() for line in list_file if line.strip()]
files = [path for path in files if not path.lower().endswith((".cs", ".xaml")) and path != "LICENSE"]
files = [path for path in files if not path.startswith(".github/workflows/")]
problems = []
checked = []
for path in files:
    with open(path, "rb") as file:
        data = file.read()
    if b"\0" in data[:8000]:
        continue
    checked.append(path)
    for number, line in enumerate(data.decode("utf-8-sig", errors="replace").split("\n"), 1):
        line = line.rstrip("\r")
        if "\t" in line:
            problems.append(f"{path}:{number}: tab character: {line!r}")
        spaces = len(line) - len(line.lstrip(" "))
        if spaces % 4:
            problems.append(f"{path}:{number}: {spaces} leading spaces: {line!r}")
print(f"{len(checked)} text files checked: {', '.join(checked) if checked else 'none'}")
if problems:
    print(f"::error::{len(problems)} indentation problems")
    print("\n".join(problems))
    sys.exit(1)
print("No tab, and every indentation is a multiple of four spaces.")
