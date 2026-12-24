# Usage: bash .github/checks/typescript_tests.sh <folder>, in the Windows build job after the solution is built, which
# installs the npm packages of PalworldRandomizer.DomRenderer. The folder is a folder of PalworldRandomizer.DomRenderer.
# Runs the tests of the files *.test.ts in the folder and the folders in it with the test runner of Node.js, which loads
# them through jiti, the version that package-lock.json locks. Then runs those of the files *.test.tsx, if the
# folder holds any, in a page of jsdom, from bundles that the bundler of the project makes, since jiti cannot load the
# JSX of React's present runtime. RendererTests/FailOnLoggedErrors.ts, which is loaded before each test file, fails a
# test that logs an error. Writes the TAP summary of each kind to <folder>.<ts or tsx>.tap in the runner's
# temporary folder. Fails when a test fails, and when a TAP summary counts no test or a failed one.
set -euo pipefail
folder="$1"
bundles="node_modules/.cache/component-tests"
error_guard="RendererTests/FailOnLoggedErrors"
cd PalworldRandomizer.DomRenderer

# Runs the test files after the first three arguments, the kind of the files and the two modules that Node.js loads
# before them, with the test runner of Node.js, and checks the summary. A file that runs for over a minute fails.
# Node.js writes its own warnings with console.error. --disable-warning leaves out the one that the mock timers of
# version 22 are experimental, so that it does not count as an error of a test.
run_tests() {
    local kind="$1" loaded="$2" guard="$3" summary="$RUNNER_TEMP/$folder.$1.tap"
    shift 3
    node --disable-warning=ExperimentalWarning --import "$loaded" --import "$guard" --test --test-timeout=60000 \
        --test-reporter=tap "$@" | tee "$summary"

    if ! grep -Eq '^# tests [1-9]' "$summary" || ! grep -Eq '^# fail 0$' "$summary"; then
        echo "::error::The TAP summary of the tests *.test.$kind in $folder counts no test or a failed one."
        exit 1
    fi
}

mapfile -t modules < <(find "$folder" -name '*.test.ts' | sort)
mapfile -t components < <(find "$folder" -name '*.test.tsx' | sort)
run_tests ts jiti/register "./$error_guard.ts" "${modules[@]}"

if [ "${#components[@]}" -gt 0 ]; then
    rm -rf "$bundles"
    node --import jiti/register Bundling/Bundle.ts --tests --outdir "$bundles" "$error_guard.ts" "${components[@]}"
    # The test runner finds no file by a path that names node_modules.
    cd "$bundles"
    run_tests tsx global-jsdom/register "./$error_guard.mjs" "${components[@]/%.tsx/.mjs}"
fi
