# Usage: bash .github/checks/typescript_tests.sh <folder>, in the Windows build job after the solution is built, which
# installs the npm packages of PalworldRandomizer.DomRenderer. The folder is a folder of PalworldRandomizer.DomRenderer.
# Runs the tests of the files *.test.ts in the folder with the test runner of Node.js, which loads them through jiti,
# the version that package-lock.json locks, and writes their TAP summary to <folder>.tap in the runner's temporary
# folder. Fails when a test fails, and when the TAP summary counts no test or a failed one.
set -euo pipefail
temp="$RUNNER_TEMP"
folder="$1"
summary="$temp/$folder.tap"
(cd PalworldRandomizer.DomRenderer && node --import jiti/register --test --test-reporter=tap "$folder"/*.test.ts) |
    tee "$summary"

if ! grep -Eq '^# tests [1-9]' "$summary" || ! grep -Eq '^# fail 0$' "$summary"; then
    echo "::error::The TAP summary of the TypeScript tests in $folder counts no test or a failed one."
    exit 1
fi
