# No tab, and leading spaces in multiples of four, two in the workflow files under
# .github/workflows/, in every file of files.txt (the tracked files .gitattributes declares
# text) except C#, the renderer's TypeScript and LICENSE. dotnet format owns the whitespace of
# C#, and the ESLint rules that the renderer's build derives from .editorconfig own that of the
# TypeScript files in PalworldRandomizer.DomRenderer/.
import os
import sys

with open(os.path.join(os.environ["RUNNER_TEMP"], "files.txt"), encoding="utf-8") as list_file:
    files = [line.strip() for line in list_file]
files = [path for path in files if not path.lower().endswith(".cs") and path != "LICENSE"
    and not (path.startswith("PalworldRandomizer.DomRenderer/") and path.endswith(".ts"))]
problems = []
for path in files:
    step = 2 if path.startswith(".github/workflows/") else 4
    with open(path, encoding="utf-8") as file:
        for number, line in enumerate(file.read().split("\n"), 1):
            if "\t" in line:
                problems.append(f"{path}:{number}: tab character: {line!r}")
            spaces = len(line) - len(line.lstrip(" "))
            if spaces % step:
                problems.append(f"{path}:{number}: {spaces} leading spaces: {line!r}")
print(f"{len(files)} text files checked.")
if problems:
    print(f"::error::{len(problems)} indentation problems")
    print("\n".join(problems))
    sys.exit(1)
print("No tab, and every indentation is a multiple of four spaces, two in workflow files.")
