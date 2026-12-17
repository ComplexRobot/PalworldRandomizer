# No line ending in a space or tab in any file of files.txt, the tracked files .gitattributes
# declares text, and trim_trailing_whitespace = true for every one of them in .editorconfig.
# Reads the files as committed in HEAD (on a pull request, the merge result actions/checkout
# checked out), not the working tree. Writes each .editorconfig of HEAD to a temporary folder and
# asks the EditorConfig library for the setting of each file's own path there, so nested files and
# every section form count. A value that is missing or anything but true fails, so no section can
# switch the rule off. Also fails when files.txt is empty, when HEAD has no .editorconfig at the
# top or when the library cannot read one. Prints the number of files checked and each file or
# line that breaks a rule.
import os
import subprocess
import sys
import tempfile

import editorconfig

TEMP = os.environ["RUNNER_TEMP"]
PROPERTY = "trim_trailing_whitespace"
CONFIG = ".editorconfig"


def git(*arguments, data=None):
    return subprocess.run(["git", *arguments], input=data, capture_output=True, check=True).stdout


# The committed bytes of each path in HEAD, read with one git cat-file --batch.
def committed(paths):
    output = git("cat-file", "--batch", data="".join(f"HEAD:{path}\n" for path in paths).encode("utf-8"))
    contents = {}
    position = 0
    for path in paths:
        end = output.index(b"\n", position)
        size = int(output[position:end].split()[2])
        contents[path] = output[end + 1:end + 1 + size]
        position = end + 2 + size
    return contents


# Writes every .editorconfig of HEAD under folder at its own path.
def write_configs(folder):
    tree = git("ls-tree", "-r", "-z", "--name-only", "HEAD").decode("utf-8").split("\0")
    paths = [path for path in tree if os.path.basename(path) == CONFIG]
    if CONFIG not in paths:
        print(f"::error::HEAD has no {CONFIG} at the top of the repository")
        sys.exit(1)
    for path, data in committed(paths).items():
        target = os.path.join(folder, path)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as file:
            file.write(data)


# What is wrong with the trim_trailing_whitespace setting that the .editorconfig files under folder
# give path, or None when it is true.
def setting_problem(folder, path):
    try:
        value = editorconfig.get_properties(os.path.join(folder, path)).get(PROPERTY)
    except editorconfig.EditorConfigError as error:
        return f"{path}: the EditorConfig library cannot read the settings: {error}"
    if value == "true":
        return None
    return f"{path}: {PROPERTY} is {'missing' if value is None else repr(value)}, not true"


with open(os.path.join(TEMP, "files.txt"), encoding="utf-8") as list_file:
    files = [line.strip() for line in list_file]
if not files:
    print("::error::files.txt lists no text file")
    sys.exit(1)
with tempfile.TemporaryDirectory(dir=TEMP) as folder:
    write_configs(folder)
    unsettled = [problem for problem in (setting_problem(folder, path) for path in files) if problem]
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
