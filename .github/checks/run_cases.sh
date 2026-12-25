# Usage: bash .github/checks/run_cases.sh <name> <command>
# Runs the command, which tests the check of that name with planted faults, unless step_needed.sh finds that the pull
# request cannot change its result.
set -euo pipefail
GITHUB_OUTPUT="$(mktemp)"
export GITHUB_OUTPUT
bash .github/checks/step_needed.sh "$1"

if ! grep -q -x left-out=yes "$GITHUB_OUTPUT"; then
    "${@:2}"
fi
