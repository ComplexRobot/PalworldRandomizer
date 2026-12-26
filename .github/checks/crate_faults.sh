# Usage: bash ../.github/checks/crate_faults.sh, in PalworldRandomizer.Desktop with cargo-deny and jq installed.
# Has cargo-deny compare the crates that the desktop host needs with the RustSec list of known faults, under the
# settings in deny.toml. Prints a warning annotation for each fault, with the crate, its version, the kind of fault and
# its page in the list, and passes, because the options lower each kind of entry in the list to a warning.
#
# cargo-deny exits nonzero when it cannot compare them. When a network fault kept it from fetching the list, which Git
# reports in the words that network_fault matches, prints a warning annotation and passes. Any other cause fails.
set -euo pipefail
source ../.github/checks/library_faults.sh
report="$RUNNER_TEMP/crate-faults.json"
network_fault="Could not resolve host|Failed to connect|timed out|Connection reset|returned error: 5|RPC failed"
network_fault+="|early EOF"

if cargo deny --locked --format json check --warn vulnerability --warn unsound --warn unmaintained --warn notice \
    advisories 2> "$report"; then
    jq -r -R 'fromjson? | .fields | select(.advisory) | .graphs[0].Krate as $crate
        | "\($crate.name) \($crate.version), \(.code): \(.advisory.title). "
        + "https://rustsec.org/advisories/\(.advisory.id)"' "$report" |
        warn_of_faults "a crate" PalworldRandomizer.Desktop/Cargo.lock
    echo "cargo-deny compared the crates with the list of known faults."
elif grep -qE "failed to fetch advisory database.*($network_fault)" "$report"; then
    cat "$report"
    echo "::warning::A network fault kept cargo-deny from the list of known faults. This run compared no crate with it."
else
    cat "$report"
    echo "::error::cargo-deny could not compare the crates with the list of known faults."
    exit 1
fi
