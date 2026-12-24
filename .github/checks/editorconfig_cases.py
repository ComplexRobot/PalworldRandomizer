# Usage: python -B .github/checks/editorconfig_cases.py <check>, where <check> is a name in CHECKS, in the check's job
# after the tracked text files are listed and with the EditorConfig package from PyPI on the PYTHONPATH, and for
# american-spelling, abbreviations and rust-names the packages of writing.py too. Runs the check on the clean tree and
# once for each of the cases that its function in CHECKS returns, each planted alone, committed, since format.sh
# compares the C# files with HEAD, and undone with git reset --hard before the next. Each check has a case for a setting
# it reads left out of .editorconfig, a case for a value it does not support, a case for a changed value and a case for
# a file that breaks the value .editorconfig declares. A case that must pass exits 0, and a case that must fail exits
# nonzero, and each prints each of its lines exactly once. Prints each run's output and each case that did not end as it
# must, and exits 1 when there was one.
import collections
import subprocess
import sys

import format_settings
import indentation
import line_endings
import line_length
import rust_format
import trailing_whitespace
from editorconfig_settings import CONFIG
from file_kinds import NPM_LOCKFILE
from git_command import git
from report import at_line, fail, fail_on_any, print_quietly
from text_files import ENCODING

MARKDOWN = "AGENTS.md"
CSHARP_FILE = ".github/checks/csharp-rules/BlankLines.cs"
TYPESCRIPT_FILE = "PalworldRandomizer.DomRenderer/Lint/TypedRules.ts"
WORKFLOW = ".github/workflows/tests.yml"
JSON_FILE = "global.json"
RUST_FILE = "PalworldRandomizer.Tauri/build.rs"
RUSTFMT_CONFIG = "PalworldRandomizer.Tauri/rustfmt.toml"
RUST_TRAIT_FILE = "PalworldRandomizer.Tauri/src/IDisk.rs"
RUST_FUNCTION_FILE = "PalworldRandomizer.Tauri/src/PageWatch.rs"
INDENTED = [CSHARP_FILE, JSON_FILE, RUST_FILE, RUSTFMT_CONFIG,
    "PalworldRandomizer.Core/Metadata/Languages.yml",
    "PalworldRandomizer.Core/PalworldRandomizer.Core.csproj", ".github/checks/prose.py", ".github/checks/format.sh",
    MARKDOWN]
TAB_LINE = "\tindented"
TWO_SPACES_LINE = "  two spaces"
LIMIT = 120
LIMIT_SETTING = f"max_line_length = {LIMIT}\n"
CSHARP_NEWLINE = "# New line preferences\ninsert_final_newline = false\n"
RUST_NEWLINE = "[*.rs]\ninsert_final_newline = false\n"
SPELLING_PASSED = ("No British spellings in comments, Markdown documents, HTML files, .txt files, declared names, "
    "string literals and regex patterns.")
LOCKFILE_VERSION = '"lockfileVersion": 3,'
COMMITTER = ["-c", "user.name=EditorConfig cases", "-c", "user.email=editorconfig-cases@example.invalid"]

# A case of a check: its name, whether it must pass, the plantings that make it, none for the clean tree, and the lines
# it must print once each.
Case = collections.namedtuple("Case", ["name", "passes", "plants", "lines"])


def read(path):
    with open(path, encoding=ENCODING, newline="") as file:
        return file.read()


def write(path, text):
    with open(path, "w", encoding=ENCODING, newline="") as file:
        file.write(text)


# A planting that replaces the one place of old in the file at the path with new.
def replace(path, old, new):
    def plant():
        text = read(path)
        if text.count(old) != 1:
            raise ValueError(f"{path} holds {old!r} {text.count(old)} times, not once")
        write(path, text.replace(old, new))
    return plant


# A planting that adds the text, which ends in a line break, to the end of each file at the paths, and the number that
# the last line of the text gets in each file, by path.
def append(paths, text):
    def plant():
        for path in paths:
            write(path, read(path) + text)
    return plant, {path: (read(path) + text).count("\n") for path in paths}


# A planting that puts the text before the start of the file at the path.
def prepend(path, text):
    return lambda: write(path, text + read(path))


def format_cases():
    changed = "::error::dotnet format changed the tracked C# files above."
    return [
        Case("Clean tree", True, [], [format_settings.PASSED]),
        Case("insert_final_newline left out for C# files", False,
            [replace(CONFIG, CSHARP_NEWLINE, "# New line preferences\n")],
            [f"{CSHARP_FILE}: insert_final_newline is missing, not true or false"]),
        Case("indent_size four", False, [replace(CONFIG, "indent_size = 4\n", "indent_size = four\n")],
            [f"{CSHARP_FILE}: indent_size is 'four', not a whole number above zero"]),
        Case("roslynator_binary_operator_new_line after", False,
            [replace(CONFIG, "roslynator_binary_operator_new_line = before\n",
                "roslynator_binary_operator_new_line = after\n")],
            [f"{CSHARP_FILE}: roslynator_binary_operator_new_line is 'after', not before"]),
        Case("insert_final_newline true for C# files", False,
            [replace(CONFIG, CSHARP_NEWLINE, CSHARP_NEWLINE.replace("false", "true"))], [changed]),
        Case("A C# file that ends in a newline", False, [append([CSHARP_FILE], "\n")[0]], [changed]),
    ]


def rust_format_cases():
    return [
        Case("Clean tree", True, [], [rust_format.PASSED]),
        Case("insert_final_newline left out for Rust files", False, [replace(CONFIG, RUST_NEWLINE, "[*.rs]\n")],
            [f"{RUST_FILE}: insert_final_newline is missing, not false"]),
        Case("insert_final_newline true for Rust files", False,
            [replace(CONFIG, RUST_NEWLINE, RUST_NEWLINE.replace("false", "true"))],
            [f"{RUST_FILE}: insert_final_newline is 'true', not false"]),
        Case("max_width 100 for rustfmt", False,
            [replace(RUSTFMT_CONFIG, f"max_width = {LIMIT}\n", "max_width = 100\n")],
            [f"{RUST_FILE}: max_width of rustfmt is 100, and .editorconfig asks for {LIMIT}"]),
        Case("tab_spaces 2 for rustfmt", False, [replace(RUSTFMT_CONFIG, "tab_spaces = 4\n", "tab_spaces = 2\n")],
            [f"{RUST_FILE}: tab_spaces of rustfmt is 2, and .editorconfig asks for 4"]),
        Case("A Rust file that ends in a newline", False, [append([RUST_FILE], "\n")[0]],
            ["::error::1 Rust files that rustfmt formats otherwise", RUST_FILE]),
        Case("A brace on a line of its own", False, [replace(RUST_FILE, "fn main() {", "fn main()\n{")],
            ["::error::1 Rust files that rustfmt formats otherwise", RUST_FILE]),
    ]


def line_length_cases():
    width = 20
    short_plant, short_lines = append([JSON_FILE], f"\n{'x' * (width + 1)}\n")
    long_plant, long_lines = append([MARKDOWN], f"{'x' * (LIMIT + 1)}\n")
    return [
        Case("Clean tree", True, [], [line_length.PASSED]),
        Case("max_line_length left out", False, [replace(CONFIG, LIMIT_SETTING, "")],
            [f"{MARKDOWN}: max_line_length is missing, not off or a whole number above zero"]),
        Case("max_line_length wide", False, [replace(CONFIG, LIMIT_SETTING, "max_line_length = wide\n")],
            [f"{MARKDOWN}: max_line_length is 'wide', not off or a whole number above zero"]),
        Case("max_line_length off for another file", False,
            [append([CONFIG], f"\n[{MARKDOWN}]\nmax_line_length = off\n")[0]],
            [f"{MARKDOWN}: max_line_length is off, which only {NPM_LOCKFILE} may have"]),
        Case(f"max_line_length {width} for one file", False,
            [append([CONFIG], f"\n[{JSON_FILE}]\nmax_line_length = {width}\n")[0], short_plant],
            [at_line(JSON_FILE, short_lines[JSON_FILE], f"{width + 1} characters, over {width}: {'x' * (width + 1)}")]),
        Case(f"A line of {LIMIT + 1} characters", False, [long_plant],
            [at_line(MARKDOWN, long_lines[MARKDOWN], f"{LIMIT + 1} characters, over {LIMIT}: {'x' * (LIMIT + 1)}")]),
    ]


# A failing case that adds a line indented by a tab to the file at the path.
def tab_case(path):
    plant, numbers = append([path], f"\n{TAB_LINE}\n")
    return Case(f"A line indented by a tab in {path}", False, [plant],
        [at_line(path, numbers[path], f"tab character: {TAB_LINE!r}")])


def indentation_cases():
    misindented = f"2 leading spaces: {TWO_SPACES_LINE!r}"
    workflow_plant, workflow_lines = append([WORKFLOW], f"{TWO_SPACES_LINE}\n")
    markdown_plant, markdown_lines = append([MARKDOWN], f"{TWO_SPACES_LINE}\n")
    return [
        Case("Clean tree", True, [], [indentation.PASSED]),
        Case("indent_size left out", False, [replace(CONFIG, "indent_size = 4\n", "")],
            [f"{MARKDOWN}: indent_size is missing, not a whole number above zero"]),
        Case("indent_style tab", False, [replace(CONFIG, "indent_style = space\n", "indent_style = tab\n")],
            [f"{MARKDOWN}: indent_style is 'tab', not space or unset"]),
        Case("indent_size 4 for the workflow files", False,
            [replace(CONFIG, "indent_size = 2\n", "indent_size = 4\n"), workflow_plant],
            [at_line(WORKFLOW, workflow_lines[WORKFLOW], misindented)]),
        Case("A line indented by two spaces", False, [markdown_plant],
            [at_line(MARKDOWN, markdown_lines[MARKDOWN], misindented)]),
        *[tab_case(path) for path in INDENTED],
        Case("Lines indented by four spaces", True, [append(INDENTED, "\n    indented\n")[0]], [indentation.PASSED]),
        Case("A line indented by a tab in LICENSE, whose indent_style is unset", True,
            [append(["LICENSE"], f"\n{TAB_LINE}\n")[0]], [indentation.PASSED]),
        Case(f"A line indented by a tab in {TYPESCRIPT_FILE}, whose indentation the lint judges", True,
            [append([TYPESCRIPT_FILE], f"\n{TAB_LINE}\n")[0]], [indentation.PASSED]),
    ]


def line_endings_cases():
    return [
        Case("Clean tree", True, [], [line_endings.PASSED]),
        Case("end_of_line left out", False, [replace(CONFIG, "end_of_line = lf\n", "")],
            [f"{MARKDOWN}: end_of_line is missing, not lf"]),
        Case("end_of_line crlf", False, [replace(CONFIG, "end_of_line = lf\n", "end_of_line = crlf\n")],
            [f"{MARKDOWN}: end_of_line is 'crlf', not lf"]),
        Case("charset left out", False, [replace(CONFIG, "charset = utf-8\n", "")],
            [f"{MARKDOWN}: charset is missing, not utf-8"]),
        Case("charset utf-8-bom", False, [replace(CONFIG, "charset = utf-8\n", "charset = utf-8-bom\n")],
            [f"{MARKDOWN}: charset is 'utf-8-bom', not utf-8"]),
        Case("A carriage return", False, [append([MARKDOWN], "line\r\n")[0]], [f"{MARKDOWN}: 1 carriage returns"]),
        Case("A byte order mark", False, [prepend(MARKDOWN, "\ufeff")], [MARKDOWN]),
    ]


def trailing_whitespace_cases():
    trailing_line = "ends in a space "
    plant, numbers = append([MARKDOWN], f"{trailing_line}\n")
    return [
        Case("Clean tree", True, [], [trailing_whitespace.PASSED]),
        Case("trim_trailing_whitespace left out", False, [replace(CONFIG, "trim_trailing_whitespace = true\n", "")],
            [f"{MARKDOWN}: trim_trailing_whitespace is missing, not true"]),
        Case("trim_trailing_whitespace false", False,
            [replace(CONFIG, "trim_trailing_whitespace = true\n", "trim_trailing_whitespace = false\n")],
            [f"{MARKDOWN}: trim_trailing_whitespace is 'false', not true"]),
        Case("A line that ends in a space", False, [plant],
            [at_line(MARKDOWN, numbers[MARKDOWN], f"ends in a space or tab: {trailing_line!r}")]),
    ]


# A case that adds the line of Rust code to the file at the path. It fails with the report of that line, or passes when
# it has none.
def rust_case(code, reported=None, path=RUST_FILE):
    plant, numbers = append([path], f"\n{code}\n")
    lines = [at_line(path, numbers[path], reported)] if reported else []
    return Case(f"{code} in {path}", not reported, [plant], lines)


# The cases of the check american-spelling. Each plants the first key of OUTSIDE_KEYS of names.py, which is a British
# spelling, so that this file holds no British spelling of its own. names.py needs the packages of writing.py, which
# only the job of american-spelling installs, so the function imports it.
def american_spelling_cases():
    import names
    word = next(iter(names.OUTSIDE_KEYS))
    key_plant = append([TYPESCRIPT_FILE], f"\nexport const BlankLineOption = {{ {word}: 1 }};\n")[0]
    string_plant, string_lines = append([TYPESCRIPT_FILE], f'\nexport const BlankLineOption = "{word}";\n')
    return [
        Case("Clean tree", True, [], [SPELLING_PASSED]),
        Case("A British spelling in the npm lock file", True,
            [replace(NPM_LOCKFILE, LOCKFILE_VERSION, f'{LOCKFILE_VERSION}\n    "{word}": true,')], [SPELLING_PASSED]),
        Case("A British spelling in another JSON file", False,
            [replace(JSON_FILE, '"sdk": {', f'"{word}": true,\n    "sdk": {{')], [at_line(JSON_FILE, 2, word)]),
        Case(f"{word} as the key of an object literal", True, [key_plant], [SPELLING_PASSED]),
        Case(f"{word} as a string literal", False, [string_plant],
            [at_line(TYPESCRIPT_FILE, string_lines[TYPESCRIPT_FILE], word)]),
        rust_case(f"fn {word.capitalize()}() {{}}", word.capitalize()),
        rust_case(f"impl Iterator for Planted {{ fn {word}() {{}} }}"),
    ]


# The cases of the check abbreviations, which are about the names of Rust.
def abbreviations_cases():
    return [
        Case("Clean tree", True, [], []),
        rust_case("struct HTMLPart;", "HTMLPart (Rust type): HTML"),
        rust_case("struct HtmlPart;"),
        rust_case("fn ReadId() { let uiID = 1; }", "uiID (Rust local): ID"),
        rust_case("pub const NPCID: u8 = 1;", "NPCID (Rust public field): NPCID"),
        rust_case("trait IUIPart<TUIKind> {}"),
    ]


# Rust code whose name breaks a rule, by the report that the check rust-names gives of it.
WRONG_RUST_NAMES = {
    "type part is not pascal_case": "struct part;",
    "type Part_list is not pascal_case": "struct Part_list;",
    "type kind is not pascal_case": "enum kind {}",
    "type overlay is not pascal_case": "union overlay { pub First: u8 }",
    "type short is not pascal_case": "type short = u8;",
    "type item is not pascal_case": "trait IPart { type item; }",
    "enum case first is not pascal_case": "enum Kind { first }",
    "type parameter value is not pascal_case": "struct Part<value>(value);",
    "constant parameter length is not pascal_case": "struct Part<const length: usize>;",
    "trait Part is not begins_with_i": "trait Part {}",
    "trait Item is not begins_with_i": "trait Item {}",
    "function read_all is not pascal_case": "fn read_all() {}",
    "function readAll is not pascal_case": "impl Part { fn readAll(&self) {} }",
    "function read is not pascal_case": "trait IPart { fn read(&self); }",
    "function _ReadAll is not pascal_case": "fn _ReadAll() {}",
    "module parts is not pascal_case": "mod parts;",
    "macro part is not pascal_case": "macro_rules! part { () => {}; }",
    "alias text is not pascal_case": "use std::fmt as text;",
    "public field count is not pascal_case": "struct Part { pub count: u8 }",
    "public field size is not pascal_case": "enum Kind { First { size: u8 } }",
    "public field _count is not pascal_case": "pub const _count: u8 = 1;",
    "public field _most is not pascal_case": "trait IPart { const _most: u8; }",
    "public field _picture is not pascal_case": "pub static _picture: u8 = 1;",
    "private field count is not underscore_camel_case": "struct Part { count: u8 }",
    "private field Count is not underscore_camel_case": "struct Part { pub(crate) Count: u8 }",
    "private field MOST_PARTS is not underscore_camel_case": "const MOST_PARTS: u8 = 1;",
    "private field MostParts is not underscore_camel_case": "pub(crate) const MostParts: u8 = 1;",
    "private field Most is not underscore_camel_case": "impl Part { const Most: u8 = 1; }",
    "private field Picture is not underscore_camel_case": "static Picture: u8 = 1;",
    "local Count is not camel_case": "fn Read() { let Count = 1; }",
    "local part_count is not camel_case": "fn Read() { let part_count = 1; }",
    "local _count is not camel_case": "fn Read() { let _count = 1; }",
    "local Most is not camel_case": "fn Read() { const Most: u8 = 1; }",
    "local First is not camel_case": "fn Read() { let (mut First, second) = Pair(); }",
    "local Size is not camel_case": "fn Read() { let Part { Size } = Next(); }",
    "local Width is not camel_case": "fn Read() { let Part { Size: Width } = Next(); }",
    "parameter Count is not camel_case": "fn Read(Count: u8) {}",
    "parameter _count is not camel_case": "fn Read(_count: u8) {}",
    "parameter part_count is not camel_case": "impl Iterator for Part { fn next(part_count: u8) {} }",
    "lambda parameter Part is not camel_case": "fn Read() { Parts().map(|Part| 1); }",
    "lambda parameter _part is not camel_case": "fn Read() { Parts().map(|_part: u8| 1); }",
    "loop counter Row is not camel_case": "fn Read() { for Row in 0..9 { Next(); } }",
    "pattern variable Part is not camel_case": "fn Read() { if let Some(Part) = Next() { Next(); } }",
    "pattern variable _most is not camel_case": "fn Read() { match Next() { _most => 1, _ => 2 } }",
    "label Rows is not camel_case": "fn Read() { 'Rows: loop { Next(); } }",
    "lifetime long_lived is not camel_case": "struct Part<'long_lived>(&'long_lived u8);",
    "local Type is not camel_case": "fn Read() { let r#Type = 1; }",
    "type P is a single letter": "struct P;",
    "enum case A is a single letter": "enum Kind { A }",
    "function F is a single letter": "fn F() {}",
    "public field X is a single letter": "struct Part { pub X: u8 }",
    "private field _x is a single letter": "struct Part { _x: u8 }",
    "alias F is a single letter": "use std::fmt as F;",
    "local x is a single letter": "fn Read() { let x = 1; }",
    "local p is a single letter": "fn Read() { for p in Parts() { Next(); } }",
    "local i is a single letter": "fn Read() { for (i, part) in Parts().enumerate() { Next(); } }",
    "parameter x is a single letter": "fn Read(x: u8) {}",
    "label a is a single letter": "fn Read() { 'a: loop { Next(); } }",
}

# Rust code whose names follow the rules, whose single letters the rules allow or whose names Rust or a library
# dictates.
RIGHT_RUST_NAMES = [
    "struct PartList;",
    "enum Kind { First, Second { Size: u8 } }",
    "union Overlay { pub First: u8 }",
    "type Short = u8;",
    "trait IPart { type Item; const Most: u8; fn Read(&self, count: u8); }",
    "struct Part<'a, 'line, T, Value, const N: usize>(&'a T, &'line Value);",
    "fn ReadAll(partCount: u8, _: u8) {}",
    "mod Parts;",
    "macro_rules! Part { () => {}; }",
    "use std::fmt as Text;",
    "use std::fmt::Write as _;",
    "struct Part { pub Count: u8, _count: u8, pub(crate) _size: u8 }",
    "pub const MostParts: u8 = 1;",
    "pub static Picture: u8 = 1;",
    "const _mostParts: u8 = 1;",
    "pub(crate) const _mostParts: u8 = 1;",
    "static _picture: u8 = 1;",
    "fn Read() { const most: u8 = 1; let mut partCount = 1; let (first, _) = Pair(); }",
    "fn Read() { let Part { Size: size, height } = Next(); }",
    "fn Read() { 'rows: for part in Parts() { Next(); } }",
    "fn Read() { let r#type = 1; }",
    "fn Read() { for i in 0..9 { Next(); } }",
    "fn Read() { for i in (0..9).rev().step_by(2) { Next(); } }",
    "fn Read() { Parts().map(|(i, p)| 1); }",
    "fn Read() { let Some(x) = Next() else { return; }; }",
    "fn Read() { match Next() { Some(x) if x > 1 => 1, None => 2, y => 3 } }",
    "use crate::Limits::_most; const _least: u8 = 1; fn Read() { match Next() { _least | _most => 1, _ => 2 } }",
    "impl Iterator for Part { type Item = u8; const lower_case: u8 = 1; fn size_hint(&self, count: u8) {} }",
    'unsafe extern "C" { static start_time: u8; fn read_all(count: u8); }',
]


def rust_names_cases():
    import rust_names
    setting = "palworld_rs_naming_{} = {}\n"
    supported = "not pascal_case, begins_with_i, camel_case or underscore_camel_case"
    renamed = rust_case("fn Read() {}", "function Read is not camel_case")
    return [
        Case("Clean tree", True, [], [rust_names.PASSED]),
        Case("palworld_rs_naming_traits left out", False,
            [replace(CONFIG, setting.format("traits", "begins_with_i"), "")],
            [f"{RUST_FILE}: palworld_rs_naming_traits is missing, {supported}"]),
        Case("palworld_rs_naming_types snake_case", False,
            [replace(CONFIG, setting.format("types", "pascal_case"), setting.format("types", "snake_case"))],
            [f"{RUST_FILE}: palworld_rs_naming_types is 'snake_case', {supported}"]),
        Case("palworld_rs_naming_members camel_case", False,
            [replace(CONFIG, setting.format("members", "pascal_case"), setting.format("members", "camel_case")),
                *renamed.plants], renamed.lines),
        *[rust_case(code, reported) for reported, code in WRONG_RUST_NAMES.items()],
        *[rust_case(code) for code in RIGHT_RUST_NAMES],
        rust_case("fn main() {}", "function main is not pascal_case", RUST_FUNCTION_FILE),
        Case("A file with another name than its type", False,
            [replace(RUST_TRAIT_FILE, "trait IDisk", "trait IDrive")], [f"{RUST_TRAIT_FILE}: holds IDrive"]),
        rust_case("struct Helper;", path=RUST_FUNCTION_FILE),
    ]


# The command that runs the check in the module with this Python.
def python_command(module):
    return [sys.executable, "-B", module.__file__]


# Each check by its name: the command that runs it and the function that returns its cases.
CHECKS = {
    "format": (["bash", ".github/checks/format.sh"], format_cases),
    "rust-format": (python_command(rust_format), rust_format_cases),
    "line-length": (python_command(line_length), line_length_cases),
    "indentation": (python_command(indentation), indentation_cases),
    "line-endings": (python_command(line_endings), line_endings_cases),
    "trailing-whitespace": (python_command(trailing_whitespace), trailing_whitespace_cases),
    "american-spelling": ([sys.executable, "-B", ".github/checks/writing.py", "american-spelling"],
        american_spelling_cases),
    "abbreviations": ([sys.executable, "-B", ".github/checks/abbreviations.py"], abbreviations_cases),
    "rust-names": ([sys.executable, "-B", ".github/checks/rust_names.py"], rust_names_cases),
}


# Plants the case, commits it, runs the command and undoes the case. Returns what did not end as it must.
def run_case(command, base, case):
    failures = []
    for plant in case.plants:
        plant()
    if case.plants:
        if not git("status", "--porcelain", "--untracked-files=no"):
            failures.append(f"{case.name}: planting the case changed nothing")
        git(*COMMITTER, "commit", "-q", "-a", "-m", case.name)
    run = subprocess.run(command, capture_output=True, text=True, encoding=ENCODING)
    git("reset", "-q", "--hard", base)
    output = run.stdout + run.stderr
    print(f"::group::{case.name}")
    print_quietly(output)
    print("::endgroup::")
    print(f"{case.name}: the check exited {run.returncode}")
    if case.passes and run.returncode:
        failures.append(f"{case.name}: the check exited {run.returncode}, not 0")
    if not case.passes and not run.returncode:
        failures.append(f"{case.name}: the check exited 0, not nonzero")
    printed = output.split("\n")
    return failures + [f"{case.name}: {printed.count(line)} lines read {line!r}, not 1" for line in case.lines
        if printed.count(line) != 1]


# Runs the command for each case. Fails when one did not end as it must.
def run_cases(check, command, cases):
    base = git("rev-parse", "HEAD").decode(ENCODING).strip()
    failures = [failure for case in cases for failure in run_case(command, base, case)]
    fail_on_any(failures, f"cases of the check {check} did not end as they must")
    print(f"Every case of the check {check} passed or failed as it must, with each of its lines once.")


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        fail(f"Usage: python -B .github/checks/editorconfig_cases.py <check>, where <check> is one of "
            f"{', '.join(CHECKS)}")
    check = sys.argv[1]
    command, cases = CHECKS[check]
    run_cases(check, command, cases())


if __name__ == "__main__":
    main()
