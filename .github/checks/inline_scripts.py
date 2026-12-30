# Usage: python -B .github/checks/inline_scripts.py, with PyYAML on the PYTHONPATH.
# Each script in the workflows of .github/workflows and in the action definitions of .github/actions holds one line,
# written on one line of the file or as a literal (|) block, so a folded (>) value fails. A script is the value of a run
# key. Each value of a matrix counts as one too, because a variable can hand it to a run key, as SESSION does in the job
# browser-cases. Finds the files by the patterns of FILES, so that it judges a new one without a change. Reads every
# YAML document in each file with PyYAML and follows aliases; GitHub Actions takes no merge keys (<<). Fails also when
# it finds no script.
import pathlib

import yaml

from report import at_line, fail, fail_on_any
from text_files import ENCODING

# GitHub reads the workflows in their folder alone, and an action from any folder.
FILES = (".github/workflows/*.yml", ".github/workflows/*.yaml", ".github/actions/**/action.yml",
    ".github/actions/**/action.yaml")
SCRIPT_KEYS = ("run", "matrix")
LITERAL = "|"


# Yields each value below the node, in document order, that stands under one of SCRIPT_KEYS at any depth. An alias is
# its anchor's node, so its values are yielded each time. in_script tells whether the node stands under such a key.
def scripts(node, in_script=False):
    if isinstance(node, yaml.MappingNode):
        for key, value in node.value:
            yield from scripts(value, in_script or key.value in SCRIPT_KEYS)
    elif isinstance(node, yaml.SequenceNode):
        for child in node.value:
            yield from scripts(child, in_script)
    elif in_script:
        yield node


# The scripts of the file at the path. PyYAML gets the open file, whose path it names in its errors.
def scripts_of(path):
    with open(path, encoding=ENCODING, newline="") as file:
        return [script for document in yaml.compose_all(file, yaml.SafeLoader) for script in scripts(document)]


# Whether the script holds more than one line, or one that the file breaks.
def is_long(script):
    count = sum(1 for line in script.value.split("\n") if line.strip())
    return count > 1 or (script.start_mark.line != script.end_mark.line and script.style != LITERAL)


# Checks the scripts of every workflow and action, and exits with 1 when one is longer than a line.
def main():
    paths = sorted(path for pattern in FILES for path in pathlib.Path().glob(pattern))
    found = [(path, script) for path in paths for script in scripts_of(path)]

    if not found:
        fail("No script found in .github/workflows and .github/actions")

    print(f"{len(found)} scripts in {len(paths)} files checked.")
    fail_on_any([at_line(path.as_posix(), script.start_mark.line + 1, "a script on more than one line")
        for path, script in found if is_long(script)], "scripts on more than one line",
        "Move each into its own file in .github/checks/, and run that file in one line.")


if __name__ == "__main__":
    main()
