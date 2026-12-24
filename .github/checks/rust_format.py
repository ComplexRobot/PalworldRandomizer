# Usage: python -B .github/checks/rust_format.py [--write]
# Each Rust file of files.txt, the tracked files .gitattributes declares text, reads as rustfmt formats it, without the
# line break at the end, which rustfmt always writes and .editorconfig leaves out for Rust files. Also fails when a file
# has another value in the rustfmt.toml that rustfmt reads for it than in the .editorconfig files for a property that
# both hold, when .editorconfig gives it a value that rustfmt cannot follow, and when files.txt lists no Rust file. With
# --write, writes each file as the check wants it. Needs rustfmt, which comes with Rust, and the EditorConfig package
# from PyPI on the PYTHONPATH.
import difflib
import os
import subprocess
import sys
import tomllib

from editorconfig_settings import CONFIG, COUNT, choice, settings
from file_kinds import RUST, has_extension
from report import exit_if_any, fail, report_any
from text_files import ENCODING, LIST, text_files

WRITE = "--write"
RUSTFMT = "rustfmt"
SUPPORTED = {
    "max_line_length": COUNT,
    "indent_size": COUNT,
    "indent_style": choice("space"),
    "end_of_line": choice("lf"),
    "insert_final_newline": choice("false"),
}
PASSED = f"Every Rust file is formatted as {RUSTFMT} formats it, with the settings of {CONFIG}."


# What rustfmt prints for the arguments in the folder, with the text on its standard input. It takes its settings for
# that text from the first rustfmt.toml in the folder or above it. Raises CalledProcessError when it exits nonzero, as
# for a text with a syntax error.
def rustfmt(*arguments, folder=".", text=""):
    run = subprocess.run([RUSTFMT, *arguments], cwd=folder, input=text, stdout=subprocess.PIPE, check=True,
        encoding=ENCODING)
    return run.stdout


# The settings of rustfmt that the values of .editorconfig ask for.
def wanted(values):
    return {
        "max_width": values["max_line_length"],
        "tab_spaces": values["indent_size"],
        "hard_tabs": False,
        "newline_style": "Unix",
    }


# A report of each setting that rustfmt reads for the file at the path and that is not the one of .editorconfig.
def other_settings(path, values):
    current = tomllib.loads(rustfmt("--print-config", "current", path))
    return [f"{path}: {name} of {RUSTFMT} is {current[name]!r}, and {CONFIG} asks for {value!r}"
        for name, value in wanted(values).items() if current[name] != value]


# The text of the file at the path, with its line breaks as they are.
def read(path):
    with open(path, encoding=ENCODING, newline="") as file:
        return file.read()


# The text of the file as rustfmt formats it, without the line break at the end.
def formatted(path):
    return rustfmt(folder=os.path.dirname(os.path.abspath(path)), text=read(path)).removesuffix("\n")


# Writes the files as the check wants them.
def write(files):
    for path in files:
        text = formatted(path)

        with open(path, "w", encoding=ENCODING, newline="") as file:
            file.write(text)


# Prints how the file at the path differs from what rustfmt makes of it, and returns whether it does.
def differs(path):
    before, after = read(path), formatted(path)
    print("\n".join(difflib.unified_diff(before.split("\n"), after.split("\n"), path, RUSTFMT, lineterm="")))
    return before != after


# Checks the Rust files, and writes them before that when the argument is WRITE.
def main():
    files = [path for path in text_files() if has_extension(path, RUST)]

    if not files:
        fail(f"{LIST} lists no Rust file")

    if sys.argv[1:] == [WRITE]:
        write(files)
    values, unsettled = settings(files, SUPPORTED)
    others = [report for path in values for report in other_settings(path, values[path])]
    print(f"{len(files)} Rust files checked.")
    exit_if_any([
        report_any(unsettled, f"settings in {CONFIG} that {RUSTFMT} cannot follow"),
        report_any(others, f"settings of {RUSTFMT} that differ from {CONFIG}"),
        report_any([path for path in files if differs(path)], f"Rust files that {RUSTFMT} formats otherwise",
            f"Run python -B .github/checks/rust_format.py {WRITE}."),
    ])
    print(PASSED)


if __name__ == "__main__":
    main()
