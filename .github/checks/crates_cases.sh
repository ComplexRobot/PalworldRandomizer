# Usage: bash .github/checks/crates_cases.sh [download], first with download and then, after the steps of the job that
# run cargo-shear, cargo-deny and crate_faults.sh on the clean tree, without it. download only fetches the crate that
# the cases plant, as download.sh says, because the cases add it without the network. Without it, runs each of the
# three as its step does once for each of its cases below, in PalworldRandomizer.Desktop or the native part with the
# case planted, undoes the case with git and keeps each run's log apart:
# - for cargo-shear, a crate that no Rust file names fails, and one that only code for another system names passes;
# - for the licenses of cargo-deny, a crate under GPL-2.0-only fails, which the AGPL-3.0 of the project does not allow,
#   and one under GPL-2.0-only or MIT passes;
# - for crate_faults.sh, a crate with a known fault passes with a warning, a list behind a port of this computer on
#   which nothing listens passes with a warning too, and a repository that holds no list fails. The native part of the
#   real-app tests shows that the script names the lock file of the package in whose folder it runs.
# A case prints each of its lines exactly once. Prints each run's log and each case that did not end as it must, and
# exits 1 when there was one.
set -uo pipefail
cases_folder="$RUNNER_TEMP/crates-cases"
faulty=rustc-serialize
faulty_version=0.3.24

if [[ "${1:-}" == download ]]; then
    package=$(mktemp -d)
    mkdir "$package/src"
    touch "$package/src/lib.rs"
    printf '%s\n' '[package]' 'name = "planted"' '[dependencies]' "$faulty = \"=$faulty_version\"" \
        > "$package/Cargo.toml"
    bash .github/checks/download.sh cargo fetch --manifest-path "$package/Cargo.toml"
    exit
fi

source .github/checks/cases.sh
cd PalworldRandomizer.Desktop
planted=(Cargo.toml Cargo.lock deny.toml SystemDisk.rs)
fault="Stack overflow in rustc_serialize when parsing deeply nested JSON"
place="file=PalworldRandomizer.Desktop/Cargo.lock,title=Known fault in a crate"

# Adds the crate that the arguments name to Cargo.toml, as cargo add takes them, and then to Cargo.lock. Records a
# failure when Cargo cannot add it, because a case without its crate can still pass.
add_crate() {
    if ! cargo add --offline "$@" || ! cargo update --offline --workspace; then
        fail "Cargo could not add $* for a case of $checked"
    fi
}

# Has cargo-deny read the list of known faults from the address in the argument.
set_fault_list() {
    sed -i "s|^\[advisories\]$|&\ndb-urls = [\"$1\"]|" deny.toml
}

# Runs the case named in the first argument with cargo-deny on a crate of the case's own under the license in the
# second argument. The further arguments are those of run_planted_case after the name.
license_case() {
    local name="$1" license="$2" crate="$cases_folder/licensed"
    shift 2
    mkdir -p "$crate/src"
    printf '%s\n' '[package]' 'name = "licensed"' 'version = "0.0.0"' "license = \"$license\"" > "$crate/Cargo.toml"
    touch "$crate/src/lib.rs"
    add_crate --path "$crate"
    run_planted_case "$name" "$@"
}

checked=cargo-shear
check_command=(cargo shear --locked --deny-warnings)
add_crate "$faulty@=$faulty_version"
position="file=Cargo.toml,line=$(line_of Cargo.toml "$faulty"),col=1"
run_planted_case "Crate that nothing uses" fail planted \
    "::error $position,title=shear/unused_dependency::unused dependency \`$faulty\` (remove this dependency)"
add_crate "$faulty@=$faulty_version"
printf '\n\n#[cfg(target_os = "android")]\nuse rustc_serialize as _;' >> SystemDisk.rs
run_planted_case "Crate that only code for another system uses" pass planted

checked=cargo-deny
check_command=(cargo deny --locked check licenses)
license_case "Crate under a license that the project cannot use" GPL-2.0-only fail planted \
    "error[rejected]: failed to satisfy license requirements" "licenses FAILED"
license_case "Crate under a choice of licenses" "GPL-2.0-only OR MIT" pass planted "licenses ok"

checked=crate_faults.sh
check_command=(bash ../.github/checks/crate_faults.sh)
compared="cargo-deny compared the crates with the list of known faults."
add_crate "$faulty@=$faulty_version"
run_planted_case "Crate with a known fault" pass planted "$compared" \
    "::warning $place::$faulty $faulty_version, vulnerability: $fault. https://rustsec.org/advisories/RUSTSEC-2022-0004"
set_fault_list https://localhost:9/list
run_planted_case "List of known faults out of reach" pass planted \
    "::warning::A network fault kept cargo-deny from the list of known faults. This run compared no crate with it."
set_fault_list https://github.com/RustSec/rustsec
run_planted_case "Repository without a list of known faults" fail planted \
    "::error::cargo-deny could not compare the crates with the list of known faults."

cd ../.github/checks/real-app-tests/native
planted=(Cargo.toml Cargo.lock)
check_command=(bash ../../crate_faults.sh)
place="${place/PalworldRandomizer.Desktop/.github/checks/real-app-tests/native}"
add_crate "$faulty@=$faulty_version"
run_planted_case "Crate with a known fault in a second package" pass planted "$compared" \
    "::warning $place::$faulty $faulty_version, vulnerability: $fault. https://rustsec.org/advisories/RUSTSEC-2022-0004"

end_cases "cases of cargo-shear, cargo-deny and crate_faults.sh" \
    "Every case of cargo-shear, cargo-deny and crate_faults.sh passed or failed as it must, with each line once."
