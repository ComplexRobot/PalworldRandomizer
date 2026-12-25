# Usage: bash .github/checks/typescript_rules.sh. Installs the node_modules of PalworldRandomizer.DomRenderer from its
# lock file when no build has installed them yet. Then runs the tests of the TypeScript lint rules,
# Lint/Tests/*.test.ts, with the test runner of Node.js, which strips the types itself. Writes their TAP summary to
# Lint.ts.tap in the runner's temporary folder, which typescript_summaries.py judges. Fails when a test fails.
set -euo pipefail
source .github/checks/npm_folder.sh
cd "$renderer"
node --version

if [ ! -d node_modules ]; then
    npm ci --ignore-scripts --no-audit --no-fund
fi

node --test --test-reporter=spec --test-reporter-destination=stdout --test-reporter=tap \
    --test-reporter-destination="$RUNNER_TEMP/Lint.ts.tap" Lint/Tests/*.test.ts
