# Usage: bash .github/checks/typescript_checks.sh, in the job typescript-tests of tests.yml, which installs the npm
# packages of PalworldRandomizer.DomRenderer first.
# Compiles and lints the TypeScript files in this folder with the compiler and the lint rules of the renderer. Then runs
# the tests of the files *.test.ts in each folder of it with the test runner of Node.js, which strips the types itself.
# Writes their TAP summary to <folder>.ts.tap in the runner's temporary folder, which typescript_summaries.py judges.
# Fails when a file breaks a rule and when a test fails.
set -euo pipefail
source .github/checks/npm_folder.sh
cd .github/checks
modules="../../$renderer/node_modules"
node "$modules/typescript-7/bin/tsc" --pretty false -p .
node "$modules/eslint/bin/eslint.js" --max-warnings 0 --config "../../$renderer/eslint.config.ts" .
mapfile -t folders < <(git ls-files '*/*.test.ts' | cut -d / -f 1 | sort -u)

for folder in "${folders[@]}"; do
    mapfile -t files < <(git ls-files "$folder/*.test.ts")
    node --test --test-timeout=60000 --test-reporter=spec --test-reporter-destination=stdout --test-reporter=tap \
        --test-reporter-destination="$RUNNER_TEMP/$folder.ts.tap" "${files[@]}"
done
