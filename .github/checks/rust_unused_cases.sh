# Usage: bash .github/checks/rust_unused_cases.sh <Python>, with Tree-sitter and its grammar of Rust on the PYTHONPATH
# and the Rust target in windows below. Runs rust_unused.py once for each case below, on a Rust package of the case's
# own under $RUNNER_TEMP/rust-unused-cases that needs no crate and has the Cargo settings of the desktop host, and keeps
# each run's log apart:
# - a constant, a static, an associated constant and a field that nothing uses fail, each with its line once, although
#   another type has a field of the same name that the code reads;
# - private names that only the arguments of a macro, a format string or a pattern use pass;
# - with Windows as the target, a constant that only its code uses passes, and one that only Linux uses fails.
# Prints each run's log and each case that did not end as it must, and exits 1 when there was one.
set -uo pipefail
python="$1"
windows=x86_64-pc-windows-msvc
target=()
cases_folder="$RUNNER_TEMP/rust-unused-cases"
checked=rust_unused.py
rm -rf "$cases_folder"
source .github/checks/cases.sh

# Runs the case named in the first argument on a package whose src/main.rs is the input of the function. The second
# argument is pass or fail, and each further argument is a line that the log must hold exactly once.
run_case() {
    local name="$1" expected="$2" package check_command log status
    shift 2
    package="$(case_path "$name")"
    mkdir -p "$package/src"
    cp -r PalworldRandomizer.Desktop/.cargo "$package"
    cat > "$package/src/main.rs"
    cat > "$package/Cargo.toml" <<'MANIFEST'
[package]
name = "case"
version = "0.0.0"
edition = "2024"

[lints.rust]
non_snake_case = "allow"
non_upper_case_globals = "allow"
MANIFEST
    cargo generate-lockfile --offline --manifest-path "$package/Cargo.toml"
    check_command=("$python" -B .github/checks/rust_unused.py "$package" "$cases_folder/target" "${target[@]}")
    judge_run "$name" "$expected" "$@"
}

run_case "Private names that nothing uses" fail "5 private names in 1 Rust files checked." \
    'warning: constant `private_unusedConstant` is never used' 'warning: static `private_unusedStatic` is never used' \
    'warning: associated constant `private_unusedMember` is never used' \
    'warning: field `private_sharedName` is never read' <<'RUST'
const _unusedConstant: u32 = 1;
static _unusedStatic: u32 = 2;

struct Read {
    _sharedName: u32,
    _read: u32,
}

struct Unread {
    _sharedName: u32,
}

impl Unread {
    const _unusedMember: u32 = 3;
}

fn main() {
    let read = Read { _sharedName: 4, _read: 5 };
    let _ = Unread { _sharedName: 6 };
    println!("{}", read._sharedName + read._read);
}
RUST
run_case "Private names that the code uses" pass "5 private names in 1 Rust files checked." \
    "The Rust code uses each of its private fields, constants and statics." <<'RUST'
const _label: &str = "Sum";
const _width: usize = 8;
static _start: u32 = 1;

struct Sum {
    _left: u32,
    _right: u32,
}

fn main() {
    let sum = Sum { _left: _start, _right: 2 };
    let Sum { _left: left, .. } = sum;
    println!("{_label} {{}} {left:>_width$} {}", sum._right);
}
RUST

target=("$windows")
run_case "Private names on another system" fail "2 private names in 1 Rust files checked." \
    'warning: constant `private_onLinux` is never used' <<'RUST'
const _onLinux: u32 = 1;
const _onWindows: u32 = 2;

fn main() {
    #[cfg(target_os = "linux")]
    println!("{_onLinux}");
    #[cfg(windows)]
    println!("{_onWindows}");
}
RUST

end_cases "cases of rust_unused.py" "Every case of rust_unused.py passed or failed as it must, with each line once."
