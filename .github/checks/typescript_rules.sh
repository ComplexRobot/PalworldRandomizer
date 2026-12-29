# Usage: bash .github/checks/typescript_rules.sh, in the job typescript-tests of tests.yml, which installs the npm
# packages of PalworldRandomizer.DomRenderer first. Runs the tests of the TypeScript lint rules, Lint/Tests/*.test.ts,
# with the test runner of Node.js, which strips the types itself. Writes their TAP summary to Lint.ts.tap in the
# runner's temporary folder, which typescript_summaries.py judges. Fails when a test fails.
set -euo pipefail
source .github/checks/npm_folder.sh
cd "$renderer"
node --version
node --test --test-reporter=spec --test-reporter-destination=stdout --test-reporter=tap \
    --test-reporter-destination="$RUNNER_TEMP/Lint.ts.tap" Lint/Tests/*.test.ts
