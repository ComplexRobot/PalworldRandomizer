# Usage: python -B .github/checks/rust_rules_cases.py, in the job Text checks after the tracked text files are
# listed and with the packages of rust_syntax.py from PyPI on the PYTHONPATH. Runs rust_rules.py on the clean tree and
# once for each case, as planted_cases.py runs them. Most cases add code to the end of RUST_FILE. A failing case names
# each line that a rule reports, and a report of another line fails it. The code is only parsed, so it calls functions
# that do not exist.
import rust_modules
import rust_rules
from file_kinds import CHECKS, DESKTOP_HOST, NATIVE_PART, RUST
from planted_cases import RUST_FILE, Case, clean_tree, planted_code, python_command, replace, run_cases
from report import at_line
from text_files import files_of, read

SYSTEM_DISK = f"{DESKTOP_HOST}/SystemDisk.rs"
DISK = f"{DESKTOP_HOST}/IDisk.rs"
SPLASH = f"{DESKTOP_HOST}/ISplash.rs"
MAIN = f"{DESKTOP_HOST}/main.rs"
RUST_TESTS = f"{CHECKS}/rust-tests"
DISK_USE = "use crate::IDisk::IDisk;"
STD_USE = "use std::error::Error;"

# The code that passes, by the rule that allows it.
ALLOWED = {
    "Blocks first in their block, below an empty line and as a value": """\
fn Planted(count: u32) -> u32 {
    // Runs for more than one.
    if count > 1 {
        Run();
    } else if count == 1 {
        Stop();
    }

    let text = match count {
        0 => "none",
        _ => {
            for index in 0..count {
                Show(index);
            }

            "some"
        }
    };
    let Some(last) = text.chars().last() else {
        return 0;
    };
    Show(last);

    // Runs on Linux.
    #[cfg(target_os = "linux")]
    while Runs() {
        Run();
    }

    count
}""",
    "A statement below the value of an if": """\
fn Planted(count: u32) {
    let text = if count > 1 {
        First()
    } else {
        Second()
    };
    Show(text);
}""",
    "The brace of a bare block": """\
fn Planted<T: Copy>(value: T) {
    Show(value);

    {
        Show(value);
    }
}""",
    "A group of uses in an inline module": """\
mod Planted {
    use std::fs;
    use std::io;
}""",
    "Placeholders without spaces and escaped braces": """\
fn Planted(name: &str) {
    println!("{name:>5} {{ name }}");
}""",
    "A function of 60 lines below its comment and attribute": "\n".join(
        ["/// Runs.", "#[inline]", "fn Planted() {", *["    Run();"] * 58, "}"]),
    "Three levels, an else if, an unsafe block and a value": """\
fn Planted(count: u32) -> u32 {
    for index in 0..count {
        if index > 3 {
            Run();
        } else if index > 2 {
            while Runs() {
                unsafe {
                    let text = if index > 1 { "some" } else { "none" };
                    Show(text);
                }
            }
        }
    }

    count
}""",
    "A public type with a private one": """\
pub struct First;
struct Second;""",
    "Statics that nothing can assign": """\
static _names: [&str; 2] = ["first", "second"];
static _sorted: LazyLock<Vec<u32>> = LazyLock::new(Sorted);""",
    "A module for one system": """\
#[cfg(unix)]
mod Planted;""",
    "An Err that the code handles": """\
fn Planted(result: Result<u32, Error>, choice: Option<u32>) {
    match result {
        Ok(count) => Show(count),
        Err(error) => Log(error),
    }

    match choice {
        Some(count) => Show(count),
        None => {}
    }
}""",
    "Match arms that know the error": """\
fn Planted(answers: Receiver<u32>) {
    loop {
        match answers.recv_timeout(Limit()) {
            Ok(count) => Show(count),
            Err(RecvTimeoutError::Disconnected) => return,
            Err(RecvTimeoutError::Timeout) => {}
        }

        match Run() {
            Ok(0) => Stop(),
            Err(error) if error.kind() == ErrorKind::NotFound => continue,
            Err(error) => Log(error),
            _ => {}
        }
    }
}""",
    "An else that handles the Err beside an Ok": """\
fn Planted() {
    if let Ok(count) = Run() {
        Show(count);
    } else {
        Log("The first run failed.");
    }

    let Ok(count) = Run() else {
        Log("The second run failed.");
        return;
    };
    Show(count);

    while let Some(count) = Next() {
        Show(count);
    }

    match Next() {
        Some(count) => Show(count),
        _ => {}
    }
}""",
    "Attributes that switch off nothing": """\
#[cfg(unix)]
#[deny(dead_code)]
#[doc = "allow"]
#[cfg_attr(unix, must_use)]
fn Planted() -> u32 {
    Run().expect("allow")
}""",
    "A function and a closure that hold a comment": """\
fn Planted() {
    // The system needs no change.
}

fn Other() {
    Run(|| {
        // The system needs no change.
    });
}""",
    "An error with a type": """\
fn Planted() -> Result<String, Box<dyn Error>> {
    Run()
}""",
    "Structs without fields that take self or have a trait": """\
struct First;

impl First {
    fn Planted(&self) {
        Run();
    }
}

struct Second;

impl Second {
    fn New() -> Self {
        Self
    }
}

impl IDisk for Second {
    fn Holds(&self, path: &Path) -> bool {
        path.exists()
    }
}""",
    "Tuples unpacked or read as a whole": """\
fn Planted() {
    let (first, second) = Run();
    Show(first, second);
    let whole = Run();
    Show(whole.0, whole.1);
    Keep(whole);
    let shown = Run();
    Show(shown.0, shown.1);
    println!("{shown:?}");
    let single = Run();
    Show(single.0);
}""",
    "Closures that read a variable around them": """\
fn Planted(count: u32) -> u32 {
    for index in 0..count {
        let show = || Show(index);
        show();
    }

    let log = || println!("{count}");
    log();
    let add = |number| number + count;
    add(1)
}""",
}

# The code that fails, with the number of each line of the code that its rule reports and the text of the report.
FAULTS = {
    "An if below another statement": ("""\
fn Planted(count: u32) {
    Run();
    if count > 1 {
        Run();
    }
}""", {3: "if without an empty line above it"}),
    "An if below the comment of an if without an empty line": ("""\
fn Planted(count: u32) {
    Run();
    // Runs for more than one.
    if count > 1 {
        Run();
    }
}""", {4: "if without an empty line above it"}),
    "Each other statement that opens a block, below another statement": ("""\
fn Planted(count: u32) {
    Run();
    match count {
        0 => Run(),
        _ => Stop(),
    }
    for index in 0..count {
        Show(index);
    }
    while Runs() {
        Run();
    }
    loop {
        break;
    }
    unsafe {
        Run();
    }
    {
        Run();
    }
    async {
        Run();
    }
    const {
        Run();
    }
}""", {line: f"{word} without an empty line above it" for line, word in {3: "match", 7: "for", 10: "while", 13: "loop",
        16: "unsafe", 19: "block", 22: "async", 25: "const"}.items()}),
    "An empty line between a comment and its if": ("""\
fn Planted(count: u32) {
    Run();

    // Runs for more than one.

    if count > 1 {
        Run();
    }
}""", {6: "if below an empty line that parts it from its comment"}),
    "A statement right below a block": ("""\
fn Planted(count: u32) -> u32 {
    if count > 1 {
        Run();
    }
    count
}""", {5: "statement without an empty line below the block above it"}),
    "A where clause above the brace": ("""\
fn Planted<T>(value: T)
where
    T: Copy,
{
    Show(value);
}""", {4: "opening brace on a line of its own"}),
    "Uses below a function and in a function": ("""\
use std::io;

fn Planted() {
    use std::fs;
    fs::read("text");
}""", {1: "use below other code", 4: "use below other code"}),
    "Spaces around the name in a placeholder": ("""\
fn Planted(name: &str) {
    println!("{ name }");
}""", {2: "space within the braces of name"}),
    "A function of 61 lines": ("\n".join(["fn Planted() {", *["    Run();"] * 59, "}"]), {1: "Planted is 61 lines"}),
    "A statement at level 4 in a closure": ("""\
fn Planted(count: u32) {
    for index in 0..count {
        if index > 1 {
            match index {
                2 => Show(index),
                _ => Run(|| {
                    if Runs() {
                        Stop();
                    }
                }),
            }
        }
    }
}""", {8: "level 4"}),
    "Match arms without a block at level 4": ("""\
fn Planted(count: u32) {
    for index in 0..count {
        while Runs() {
            if index > 1 {
                match index {
                    2 => Show(index),
                    _ => Stop(),
                }
            }
        }
    }
}""", {6: "level 4", 7: "level 4"}),
    "A statement at level 4 in a loop and the else of a let": ("""\
fn Planted(count: u32) {
    loop {
        for index in 0..count {
            let Some(last) = Find(index) else {
                while Runs() {
                    Stop();
                }

                return;
            };
            Show(last);
        }
    }
}""", {6: "level 4"}),
    "A public trait, a public alias and a public union": ("""\
pub trait IFirst {}
pub type Second = u32;
pub union Third {
    pub First: u32,
}""", {2: "3 public types"}),
    "Two public types": ("""\
pub struct First;
pub(crate) enum Second {
    Only,
}""", {2: "2 public types"}),
    "Statics that code can assign": ("""\
static mut _count: u32 = 0;
static _lock: std::sync::Mutex<u32> = std::sync::Mutex::new(0);
struct Held {
    Count: AtomicU32,
}
static _held: Held = Held::New();
thread_local! {
    static _cell: Cell<u32> = Cell::new(0);
}""", {1: "static _count", 2: "static _lock", 6: "static _held", 7: "thread_local!"}),
    "Paths of modules": ("""\
#[path = "Other.rs"]
mod Planted;
#[cfg_attr(unix, path = "Unix.rs")]
mod System;""", {1: "path of the module Planted", 3: "path of the module System"}),
    "Attributes that switch off a lint or rustfmt": ("""\
#![allow(dead_code)]
#![expect(dead_code, reason = "Another system uses it.")]
#[allow(dead_code)]
#[expect(clippy::unwrap_used, reason = "The value exists.")]
#[cfg_attr(unix, expect(dead_code))]
#[rustfmt::skip]
#[cfg_attr(unix, rustfmt::skip)]
fn Planted() {
    Run();
}""", {1: "attribute allow", 2: "attribute expect", 3: "attribute allow", 4: "attribute expect", 5: "attribute expect",
        6: "attribute rustfmt::skip", 7: "attribute rustfmt::skip"}),
    "Match arms that leave without a word of the error": ("""\
fn Planted() -> Result<(), Error> {
    for index in 0..9 {
        match Run(index) {
            Ok(count) => Show(count),
            Err(_) => continue,
        }

        match Run(index) {
            Ok(count) => Show(count),
            _ => {}
        }
    }

    match Run(0) {
        Ok(count) => Show(count),
        Err(Error::Timeout) => Stop(),
        Err(error) if Stops() => return Ok(()),
        other => return,
    }
}""", {line: "match arm that drops an Err" for line in (5, 10, 17, 18)}),
    "Errors beside an Ok": ("""\
fn Planted() {
    if let Ok(count) = Run() {
        Show(count);
    }

    if let Ok(count) = Run() && count > 1 {
        Show(count);
    } else {
        return;
    }

    while let Ok(count) = Run() {
        Show(count);
    }

    while let Err(_) = Run() {}

    let Ok(count) = Run() else {
        return;
    };
    Show(count);
}""", {2: "if let that drops an Err", 6: "if let that drops an Err", 12: "while let that drops an Err",
        16: "while let that drops an Err", 18: "let with an else that drops an Err"}),
    "Dropped errors": ("""\
fn Planted(result: Result<u32, Error>) {
    match result {
        Ok(count) => Show(count),
        Err(_) => {}
    }

    if let Err(error) = Run() {
        // The app needs no change.
    }
}""", {4: "match arm that drops an Err", 7: "if let that drops an Err"}),
    "An empty function and an empty closure": ("""\
fn Planted() {}

fn Other() {
    Run(|| {});
}""", {1: "Planted", 4: "closure"}),
    "Texts and () as errors": ("""\
fn First() -> Result<u32, String> {
    Run()
}

fn Second() -> Result<u32, &'static str> {
    Run()
}

fn Third() -> std::result::Result<u32, ()> {
    Run()
}""", {1: "Result with the error String", 5: "Result with the error &'static str", 9: "Result with the error ()"}),
    "A struct that only groups functions": ("""\
struct Planted;

impl Planted {
    fn First() {
        Run();
    }
}""", {1: "struct Planted"}),
    "Tuples read by number": ("""\
fn Planted() {
    let pair = Run();
    Show(pair.0);
    println!("{}", pair.1);

    for entry in Entries() {
        Show(entry.0, entry.1);
    }
}""", {2: "tuple pair", 6: "tuple entry"}),
    "A named closure that reads nothing around it": ("""\
fn Planted(count: u32) -> u32 {
    let double = |number| number * 2;
    double(count)
}""", {2: "closure double"}),
}


# A case that adds the code to the end of the file at the path, with the reports of its lines and those of other lines.
def planted(name, code, reports, path=RUST_FILE, others=()):
    return planted_code(name, path, code, reports, rust_rules.PASSED, others)


# The report of the first line of the file at the path that holds the code.
def at_code(path, code, text):
    number = next(number for number, line in enumerate(read(path).split("\n"), 1) if code in line)
    return at_line(path, number, text)


# The case of a crate whose root ROOTS of rust_modules.py does not name, with a report of each of its files.
def outside_case():
    paths = [path for path in files_of("Rust", RUST) if path.startswith(f"{RUST_TESTS}/")]
    return Case("Rust files outside of each crate", False, [replace(rust_modules.__file__, '"HostTests.rs", ', "")],
        [at_line(path, 1, "neither its folder nor one above it holds the root of a crate") for path in paths])


# The cases of the cycles between modules, in which SystemDisk.rs depends on IDisk.rs and main.rs on both. In the tests
# of the desktop host, ProgramFileTests.rs depends on MadeUpDisk.rs, and that on IDisk.rs in the folder of the host.
def cycle_cases():
    disk_line = at_code(SYSTEM_DISK, DISK_USE, "SystemDisk depends on IDisk")
    return [
        planted("A module that names another in one direction", "fn Planted() {\n    Show(crate::IDisk::IDisk);\n}",
            {}, SPLASH),
        planted("Two modules in a cycle, through the code of a macro",
            'fn Planted() {\n    println!("{}", crate::SystemDisk::SystemDisk);\n}',
            {2: "IDisk depends on SystemDisk"}, DISK, [disk_line]),
        planted("Two modules in a cycle, through a list of an inline module",
            "mod Planted {\n    use super::super::{\n        // The disk.\n        SystemDisk::SystemDisk,\n    };\n}",
            {4: "IDisk depends on SystemDisk"}, DISK, [disk_line]),
        planted("A module in a cycle with the root of its crate", "fn Planted() {\n    Show(crate::OpenWindow);\n}",
            {2: "SystemDisk depends on crate"}, SYSTEM_DISK,
            [at_code(MAIN, "SystemDisk::SystemDisk", "crate depends on SystemDisk")]),
        planted("Two modules in a cycle in a crate deeper in the repo",
            "fn Planted() {\n    Show(crate::LastTold::LastTold);\n}", {2: "Driver depends on LastTold"},
            f"{NATIVE_PART}/Driver.rs", [at_code(f"{NATIVE_PART}/LastTold.rs", "use crate::Driver::Driver;",
                "LastTold depends on Driver")]),
        planted("Two modules in a cycle in the tests of the desktop host",
            "fn Planted() {\n    Show(crate::ProgramFileTests::Find);\n}",
            {2: "MadeUpDisk depends on ProgramFileTests"}, f"{RUST_TESTS}/MadeUpDisk.rs",
            [at_code(f"{RUST_TESTS}/ProgramFileTests.rs", "use crate::MadeUpDisk::MadeUpDisk;",
                "ProgramFileTests depends on MadeUpDisk")]),
        planted("A root that names a module, which names one from the folder of another crate",
            "fn Planted() {\n    Show(crate::MadeUpDisk::MadeUpDisk);\n}", {}, f"{RUST_TESTS}/HostTests.rs"),
    ]


# The case of the clean tree, those of ALLOWED and FAULTS and those that change more than one place.
def cases():
    std_line = read(SYSTEM_DISK).split("\n").index(STD_USE) + 1
    return [
        clean_tree(rust_rules.PASSED),
        *[planted(name, code, {}) for name, code in ALLOWED.items()],
        *[planted(name, code, reports) for name, (code, reports) in FAULTS.items()],
        Case("An empty line between two uses", False, [replace(SYSTEM_DISK, STD_USE, f"\n{STD_USE}")],
            [at_line(SYSTEM_DISK, std_line + 1, "use apart from the use above it")]),
        outside_case(),
        *cycle_cases(),
    ]


if __name__ == "__main__":
    run_cases("rust-rules", python_command(rust_rules), cases(), names_every_report=True)
