# Usage: bash .github/checks/npm_faults.sh, with npm and jq installed.
# Has npm audit compare the packages in PalworldRandomizer.DomRenderer/package-lock.json with the faults that the npm
# registry knows. Prints a warning annotation for each fault, with the package, its version, how severe the fault is,
# the versions that have it and its advisory, and passes, because no fault reaches the audit level none.
#
# npm audit exits nonzero when it cannot compare them. When a network fault or a fault of the registry kept it from the
# answer, which its message shows by the words that network_fault matches or its status by a number from 500, prints a
# warning annotation and passes. Any other cause fails.
set -euo pipefail
source .github/checks/library_faults.sh
cd PalworldRandomizer.DomRenderer
report="$RUNNER_TEMP/npm-faults.json"
network_fault="ENOTFOUND|EAI_AGAIN|ECONNREFUSED|ECONNRESET|ETIMEDOUT|ENETUNREACH|EHOSTUNREACH|timeout|socket hang up"

if npm audit --package-lock-only --audit-level=none --json > "$report"; then
    jq -r --slurpfile lock package-lock.json '.vulnerabilities[] | .nodes[] as $node | .via[] | objects
        | "\(.name) \($lock[0].packages[$node].version), \(.severity): \(.title) (in \(.range)). \(.url)"' "$report" |
        warn_of_faults "an npm package" PalworldRandomizer.DomRenderer/package-lock.json
    echo "npm audit compared the packages with the known faults."
elif jq -e --arg network "$network_fault" '.statusCode >= 500 or (.message | test($network; "i"))' "$report" \
    > /dev/null; then
    cat "$report"
    echo "::warning::A network fault kept npm audit from the known faults. This run compared no npm package with them."
else
    cat "$report"
    echo "::error::npm audit could not compare the packages with the known faults."
    exit 1
fi
