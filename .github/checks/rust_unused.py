# Usage: python -B .github/checks/rust_unused.py <package> <target folder>, with Tree-sitter and its grammar of Rust
# from PyPI on the PYTHONPATH.
# Fails when nothing uses a private field, constant or static of the Rust package in the folder. These names start with
# an underscore, and the Rust compiler reports no unused name that does. So the check copies the package to a folder
# beside it, where the relative paths of the package still lead to the same files, puts PREFIX before each such name in
# the Rust files of the copy and has Cargo check the copy, whose settings fail on a warning. The compiler then reports
# each of these names that nothing uses, on the system that the check runs on.
#
# Tree-sitter finds the declared names and each place that holds one: an identifier, those in the arguments of a macro
# included, or a word of a string, because a format string such as "{_name}" reads a constant. Another string that
# holds such a word changes too, which no check of the copy notices. Cargo takes the crates that the package needs from
# the target folder, where a lint with the same profile has left them. Prints how many names and files it read. Fails
# also when the package has no Rust file or one with a syntax error, and when Cargo cannot compile the copy.
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

import tree_sitter_rust
from tree_sitter import Language, Parser, Query, QueryCursor

from report import fail
from text_files import ENCODING

RUST = Language(tree_sitter_rust.language())
CAPTURE = "name"
DECLARED = Query(RUST, f"[(field_declaration name: _ @{CAPTURE}) (const_item name: _ @{CAPTURE})"
    f" (static_item name: _ @{CAPTURE})]")
WRITTEN = Query(RUST, "[(identifier) (field_identifier) (shorthand_field_identifier) (string_content)]"
    f" @{CAPTURE}")

# A word that starts with an underscore and holds more than that, and what the check puts before it in the copy.
PRIVATE = re.compile(r"\b_\w+")
PREFIX = "private"


# The nodes that the query captures in the Rust file at the path.
def captured(query, path):
    root = Parser(RUST).parse(path.read_bytes()).root_node

    if root.has_error:
        fail(f"Tree-sitter finds a syntax error in {path.name}")
    return QueryCursor(query).captures(root).get(CAPTURE, [])


# The private names of the fields, constants and statics that the Rust file at the path declares.
def declared(path):
    names = {node.text.decode(ENCODING) for node in captured(DECLARED, path)}
    return {name for name in names if PRIVATE.fullmatch(name)}


# The text of an identifier or a string with PREFIX before each of the names.
def renamed(text, names):
    return PRIVATE.sub(lambda word: f"{PREFIX}{word[0]}" if word[0] in names else word[0], text)


# Puts PREFIX before each of the names in the Rust file at the path, from the last place to the first, so that the
# places before a change stay where they are.
def rename(path, names):
    source = path.read_bytes()

    for node in sorted(captured(WRITTEN, path), key=lambda node: node.start_byte, reverse=True):
        text = renamed(node.text.decode(ENCODING), names).encode(ENCODING)
        source = source[:node.start_byte] + text + source[node.end_byte:]
    path.write_bytes(source)


# Has Cargo check the copy of the package, and exits with 1 when it reports a name that nothing uses.
def main():
    package, target = (pathlib.Path(argument).resolve() for argument in sys.argv[1:])

    with tempfile.TemporaryDirectory(dir=package.parent, prefix=f"{package.name}.") as copy:
        shutil.copytree(package, copy, dirs_exist_ok=True)
        files = list(pathlib.Path(copy).rglob("*.rs"))

        if not files:
            fail(f"{package.name} holds no Rust file")
        names = set().union(*map(declared, files))

        for path in files:
            rename(path, names)
        print(f"{len(names)} private names in {len(files)} Rust files checked.", flush=True)
        check = subprocess.run(["cargo", "check", "--release", "--locked", "--target-dir", target], cwd=copy)

    if check.returncode:
        fail(f"Cargo rejects the copy of {package.name}, in which {PREFIX}_name stands for each private _name. Delete "
            "each name that nothing uses.")
    print("The Rust code uses each of its private fields, constants and statics.")


if __name__ == "__main__":
    main()
