# Usage: python -B .github/checks/rust_unused.py <package> <target folder> [system], with the packages of
# rust_syntax.py from PyPI on the PYTHONPATH. Cargo checks the package for the system, by the name that
# Rust gives it, or for the one that the check runs on.
# Fails when nothing uses a private field, constant or static of the Rust package in the folder. These names start with
# an underscore, and the Rust compiler reports no unused name that does. So the check copies the package to a folder
# beside it, where the relative paths of the package still lead to the same files, puts PREFIX before each such name in
# the Rust files of the copy and has Cargo check the copy, whose settings fail on a warning. The compiler then reports
# each of these names that nothing uses on that system.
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

from report import fail
from rust_declarations import FIELDS
from rust_syntax import IDENTIFIER, parsed, text_of
from text_files import ENCODING, read, write

# The nodes whose text can hold a declared name.
WRITTEN = (IDENTIFIER, "field_identifier", "shorthand_field_identifier", "string_content")

# A word that starts with an underscore and holds more than that, and what the check puts before it in the copy.
PRIVATE = re.compile(r"\b_\w+")
PREFIX = "private"


# The private names of the fields, constants and statics that the Rust files declare.
def declared(files):
    names = {text_of(item.child_by_field_name("name")) for file in files for item in file.of(*FIELDS)}
    return {name for name in names if PRIVATE.fullmatch(name)}


# The text of an identifier or a string with PREFIX before each of the names.
def renamed(text, names):
    return PRIVATE.sub(lambda word: f"{PREFIX}{word[0]}" if word[0] in names else word[0], text)


# Puts PREFIX before each of the names in the Rust file on the disk, from the last place to the first, so that the
# places before a change stay where they are.
def rename(file, names):
    source = read(file.path).encode(ENCODING)

    for node in sorted(file.of(*WRITTEN), key=lambda node: node.start_byte, reverse=True):
        text = renamed(text_of(node), names).encode(ENCODING)
        source = source[:node.start_byte] + text + source[node.end_byte:]
    write(file.path, source.decode(ENCODING))


# Has Cargo check the copy of the package, and exits with 1 when it reports a name that nothing uses.
def main():
    package, target_folder = (pathlib.Path(argument).resolve() for argument in sys.argv[1:3])
    system = [f"--target={name}" for name in sys.argv[3:]]

    with tempfile.TemporaryDirectory(dir=package.parent, prefix=f"{package.name}.") as copy:
        shutil.copytree(package, copy, dirs_exist_ok=True)
        files = parsed([str(path) for path in pathlib.Path(copy).rglob("*.rs")])

        if not files:
            fail(f"{package.name} holds no Rust file")
        names = declared(files)

        for file in files:
            rename(file, names)
        print(f"{len(names)} private names in {len(files)} Rust files checked.", flush=True)
        check = subprocess.run(
            ["cargo", "check", "--release", "--locked", "--target-dir", target_folder, *system], cwd=copy)

    if check.returncode:
        fail(f"Cargo rejects the copy of {package.name}, in which {PREFIX}_name stands for each private _name. Delete "
            "each name that nothing uses.")
    print("The Rust code uses each of its private fields, constants and statics.")


if __name__ == "__main__":
    main()
