# Usage: python -B .github/checks/rust_names.py
# Each name that a Rust file of files.txt declares, the tracked files .gitattributes declares text, has the style that
# .editorconfig gives its kind, and none is a single letter, also after an underscore, except the kinds of
# SINGLE_LETTERS, or holds an abbreviation that breaks the rule for them, which the patterns of Abbreviations.txt find.
# rust_declarations.py gives the names with their kinds, without those that Rust or a library dictates. No style but
# that of private fields allows an underscore, so a local, a parameter or a function that starts with one fails, which
# would hide from the compiler that nothing uses it. A file that holds types for other files has the name of one of
# them, except the files that Rust starts at.
#
# Also fails when .editorconfig gives a Rust file no style of STYLES for a kind, when files.txt lists no Rust file and
# when no name is read. Needs the packages of rust_syntax.py and the EditorConfig package from PyPI on the PYTHONPATH.
# Run it with -B, so that it writes no cache folder into the repo.
import os
import re

import rust_declarations as rust
from abbreviation_pattern import read_pattern
from editorconfig_settings import CONFIG, choice, settings
from report import at_line, exit_if_any, fail, report_any
from rust_syntax import read_files, text_of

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

# The letter that starts the name of a kind before a capital and is no part of its words.
PREFIXES = {rust.TRAIT: re.compile(r"^I(?=[A-Z])"), rust.TYPE_PARAMETER: re.compile(r"^T(?=[A-Z])")}
PASSED = "Every name that the Rust files declare follows the naming rules."


# The name without the letter of PREFIXES that starts the names of its kind.
def without_prefix(kind, name):
    return PREFIXES[kind].sub("", name) if kind in PREFIXES else name


# What the name of the kind breaks, where values holds the settings of its file and abbreviation is the pattern that
# finds a wrong abbreviation.
def faults(kind, name, values, abbreviation):
    style = values[SETTINGS[kind]]

    if not STYLES[style].fullmatch(name):
        yield f"{kind} {name} is not {style}"

    if kind not in SINGLE_LETTERS and SINGLE_LETTER.fullmatch(name):
        yield f"{kind} {name} is a single letter"

    if abbreviation.search(without_prefix(kind, name)):
        yield f"{kind} {name} holds an abbreviation in the wrong case"


# The names of the types that the file holds for other files.
def file_types(file):
    return [text_of(node) for node in file.captured(rust.QUERY).get(rust.FILE_TYPE, [])]


# Whether the file at the path holds types for other files and has the name of none of them.
def is_misnamed(path, types):
    stem = os.path.splitext(os.path.basename(path))[0]
    return bool(types) and stem not in types and not rust.is_main_file(path)


# Checks the Rust files, and exits with 1 when a name breaks a rule.
def main():
    files = read_files()
    names = [(file.path, *declared) for file in files for declared in rust.declared_names(file)]

    if not names:
        fail("No name read that a Rust file declares")

    values, unsettled = settings([file.path for file in files], SUPPORTED)
    abbreviation = read_pattern()
    broken = [at_line(path, line, fault) for path, line, kind, name in names if path in values
        for fault in faults(kind, name, values[path], abbreviation)]
    types = {file.path: file_types(file) for file in files}
    misnamed = [f"{path}: holds {', '.join(held)}" for path, held in types.items() if is_misnamed(path, held)]
    print(f"{len(names)} declared names in {len(files)} Rust files checked.")
    exit_if_any([
        report_any(unsettled, f"naming settings in {CONFIG} that the check does not support"),
        report_any(broken, "Rust names that break the naming rules",
            f"{CONFIG} gives the style of each kind of name, and only loop counters, lambda parameters, generic "
            "parameters and pattern variables may be a single letter. Case an abbreviation as a word, as in HtmlTag, "
            "keep both capitals of one with two letters, as in UIColor, and write Id and Ok."),
        report_any(misnamed, "Rust files that do not have the name of a type they hold",
            "Name each file like the type that other files use from it."),
    ])
    print(PASSED)


if __name__ == "__main__":
    main()
