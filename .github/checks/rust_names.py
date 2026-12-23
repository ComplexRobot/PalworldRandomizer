# Usage: python -B .github/checks/rust_names.py
# Each name that a Rust file of files.txt declares, the tracked files .gitattributes declares text, has the style that
# .editorconfig gives its kind, and none is a single letter, also after an underscore, except the kinds of
# SINGLE_LETTERS. names.py reads the names, and rust_declarations.py tells their kinds and leaves out the names that
# Rust or a library dictates. No style but that of private fields allows an underscore, so a local, a parameter or a
# function that starts with one fails, which would hide from the compiler that nothing uses it. A file that holds types
# for other files has the name of one of them, except the files that Rust starts at.
#
# Also fails when .editorconfig gives a Rust file no style of STYLES for a kind, when files.txt lists no Rust file and
# when no name is read. Needs the packages of names.py and the EditorConfig package from PyPI on the PYTHONPATH. Run it
# with -B, so that importing names.py writes no cache folder into the repo.
import os
import re

import names
import prose
import rust_declarations as rust
from editorconfig_settings import CONFIG, choice, settings
from file_kinds import RUST, has_extension
from report import at_line, exit_if_any, fail, report_any
from text_files import LIST, text_files

# The naming styles that the settings may give, as the dotnet_naming_style keys of .editorconfig set them for C#.
STYLES = {
    "pascal_case": re.compile(r"[A-Z][^\W_]*"),
    "begins_with_i": re.compile(r"I[A-Z][^\W_]*"),
    "camel_case": re.compile(r"[a-z][^\W_]*"),
    "underscore_camel_case": re.compile(r"_[a-z][^\W_]*"),
}

# The kinds of declaration whose style each setting of .editorconfig gives.
KINDS = {
    "palworld_rs_naming_types": (rust.TYPE, rust.ENUM_CASE, rust.TYPE_PARAMETER, rust.CONSTANT_PARAMETER),
    "palworld_rs_naming_traits": (rust.TRAIT,),
    "palworld_rs_naming_members": (rust.FUNCTION, rust.MODULE, rust.MACRO, rust.ALIAS, rust.PUBLIC_FIELD),
    "palworld_rs_naming_private_fields": (rust.PRIVATE_FIELD,),
    "palworld_rs_naming_locals_parameters": (rust.LOCAL, rust.PARAMETER, rust.LAMBDA_PARAMETER, rust.LOOP_COUNTER,
        rust.PATTERN_VARIABLE, rust.LABEL, rust.LIFETIME),
}
SETTINGS = {kind: setting for setting, kinds in KINDS.items() for kind in kinds}
SUPPORTED = dict.fromkeys(KINDS, choice(*STYLES))

# The kinds of declaration that may have a single letter as their name.
SINGLE_LETTERS = {rust.LOOP_COUNTER, rust.LAMBDA_PARAMETER, rust.PATTERN_VARIABLE, rust.TYPE_PARAMETER,
    rust.CONSTANT_PARAMETER, rust.LIFETIME}
SINGLE_LETTER = re.compile(r"_?[^\W_]")
PASSED = "Every name that the Rust files declare follows the naming rules."


# The names that the file declares, each as a Found of names.py, and the names of the types that it holds for other
# files.
def read(path, text):
    types = names.RUST.captured(path, text).get(rust.FILE_TYPE, [])
    return names.rust_texts(path, text)[names.NAME], [node.text.decode() for node in types]


# What the name breaks, where values holds the settings of its file.
def faults(name, values):
    style = values[SETTINGS[name.declaration]]
    if not STYLES[style].fullmatch(name.text):
        yield f"{name.declaration} {name.text} is not {style}"
    if name.declaration not in SINGLE_LETTERS and SINGLE_LETTER.fullmatch(name.text):
        yield f"{name.declaration} {name.text} is a single letter"


# Whether the file at the path holds types for other files and has the name of none of them.
def is_misnamed(path, types):
    stem = os.path.splitext(os.path.basename(path))[0]
    return bool(types) and stem not in types and not rust.is_main_file(path)


def main():
    files = [path for path in text_files() if has_extension(path, RUST)]
    if not files:
        fail(f"{LIST} lists no Rust file")
    found, problems = prose.read_all(files, {}, dict.fromkeys(RUST, read))
    prose.fail_on_unreadable(problems)
    count = sum(len(declared) for _, (declared, _) in found)
    if not count:
        fail("No name read that a Rust file declares")
    values, unsettled = settings(files, SUPPORTED)
    broken = [at_line(path, name.line, fault) for path, (declared, _) in found if path in values
        for name in declared for fault in faults(name, values[path])]
    misnamed = [f"{path}: holds {', '.join(types)}" for path, (_, types) in found if is_misnamed(path, types)]
    print(f"{count} declared names in {len(files)} Rust files checked.")
    exit_if_any([
        report_any(unsettled, f"naming settings in {CONFIG} that the check does not support"),
        report_any(broken, "Rust names that break the naming rules",
            f"{CONFIG} gives the style of each kind of name, and only loop counters, lambda parameters, generic "
            "parameters and pattern variables may be a single letter."),
        report_any(misnamed, "Rust files that do not have the name of a type they hold",
            "Name each file like the type that other files use from it."),
    ])
    print(PASSED)


if __name__ == "__main__":
    main()
