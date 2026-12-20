# The settings that the .editorconfig files committed in HEAD give tracked files, for the checks that enforce an
# EditorConfig property. On a pull request, HEAD is the merge result actions/checkout checked out. Writes each
# .editorconfig of HEAD to a temporary folder and asks the EditorConfig library for the settings of each file's own path
# there, so nested files and every section form count and edits to the working tree play no part. Needs the
# EditorConfig package from PyPI on the PYTHONPATH.
import os
import subprocess
import sys
import tempfile

import editorconfig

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


# Writes every .editorconfig of HEAD under folder at its own path. Exits when HEAD has none at the top of the repo.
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


# A reader of a property whose value must be one of the choices: gives the value, or None for any other value.
def choice(*choices):
    return lambda value: value if value in choices else None


# Reads a property whose value must be a whole number above zero: gives the number, or None for any other value.
def count(value):
    return int(value) if value.isdecimal() and int(value) > 0 else None


# The values that .editorconfig gives each path for the properties, by path and then by property, and a line for each
# value that is missing or that the check does not support. properties maps each property to its reader, which turns
# the value into the one the check uses or gives None when the check does not support it, and to a description of the
# values the check supports. A path with any such value, or whose settings the library cannot read, is left out of the
# values.
def settings(paths, properties):
    values = {}
    problems = []
    with tempfile.TemporaryDirectory(dir=os.environ["RUNNER_TEMP"]) as folder:
        write_configs(folder)
        for path in paths:
            try:
                found = editorconfig.get_properties(os.path.join(folder, path))
            except editorconfig.EditorConfigError as error:
                problems.append(f"{path}: the EditorConfig library cannot read the settings: {error}")
                continue
            parsed = {}
            for name, (reader, supported) in properties.items():
                value = found.get(name)
                parsed[name] = None if value is None else reader(value)
                if parsed[name] is None:
                    shown = "missing" if value is None else repr(value)
                    problems.append(f"{path}: {name} is {shown}, not {supported}")
            if None not in parsed.values():
                values[path] = parsed
    return values, problems
