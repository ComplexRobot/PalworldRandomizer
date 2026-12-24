# Usage: python -B .github/checks/rust_names_cases.py, in the job of the Rust names after the tracked text files are
# listed and with the packages of rust_names.py from PyPI on the PYTHONPATH. Runs rust_names.py on the clean tree and
# once for each case, as planted_cases.py runs them. Most cases add a line of Rust code to the end of RUST_FILE. The
# code is only parsed, so it calls functions that do not exist.
import rust_names
from editorconfig_settings import CONFIG
from planted_cases import Case, append, python_command, replace, run_cases
from report import at_line

RUST_FILE = "PalworldRandomizer.Tauri/build.rs"
RUST_TRAIT_FILE = "PalworldRandomizer.Tauri/src/IDisk.rs"
RUST_FUNCTION_FILE = "PalworldRandomizer.Tauri/src/PageWatch.rs"
WRONG_ABBREVIATION = "holds an abbreviation in the wrong case"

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
    f"type HTMLPart {WRONG_ABBREVIATION}": "struct HTMLPart;",
    f"local uiID {WRONG_ABBREVIATION}": "fn Read() { let uiID = 1; }",
    f"public field NPCID {WRONG_ABBREVIATION}": "pub const NPCID: u8 = 1;",
    f"function LoadJs {WRONG_ABBREVIATION}": "fn LoadJs() {}",
}

# Rust code whose names follow the rules, whose single letters the rules allow or whose names Rust or a library
# dictates.
RIGHT_RUST_NAMES = [
    "struct PartList;",
    "struct HtmlPart;",
    "fn ReadId() {}",
    "trait IUIPart<TUIKind> {}",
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


# A case that adds the line of Rust code to the file at the path. It fails with the report of that line, or passes when
# it has none.
def rust_case(code, reported=None, path=RUST_FILE):
    plant, numbers = append([path], f"\n{code}\n")
    lines = [at_line(path, numbers[path], reported)] if reported else []
    return Case(f"{code} in {path}", not reported, [plant], lines)


# The cases of the check, which also change the settings that it reads.
def cases():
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


if __name__ == "__main__":
    run_cases("rust-names", python_command(rust_names), cases())
