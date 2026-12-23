# Usage: bash .github/checks/typescript_rules.sh. Installs the node_modules of PalworldRandomizer.DomRenderer from its
# lock file when no build has installed them yet. Then runs the tests of the TypeScript lint rules,
# Lint/Tests/*.test.ts, with the test runner of Node.js, which strips the types itself. Writes their TAP summary to
# Lint.ts.tap in the runner's temporary folder. Fails when a test fails, when the runner ran no test and when a test
# file registered none, which the runner counts as one passing test named for the file.
set -euo pipefail
cd PalworldRandomizer.DomRenderer
report="$RUNNER_TEMP/Lint.ts.tap"
node --version

if [ ! -d node_modules ]; then
    npm ci --ignore-scripts --no-audit --no-fund
fi

node --test --test-reporter=spec --test-reporter-destination=stdout --test-reporter=tap \
    --test-reporter-destination="$report" Lint/Tests/*.test.ts
count="$(sed -n 's/^# tests \([0-9][0-9]*\)$/\1/p' "$report")"
empty="$(sed -n 's/^\(not \)\{0,1\}ok [0-9][0-9]* - \(.*\.test\.ts\)$/\2/p' "$report")"

if [ -n "$empty" ]; then
    echo "::error::These TypeScript rule test files registered no test: ${empty//$'\n'/ }"
    exit 1
fi

if [ -z "$count" ] || [ "$count" -eq 0 ]; then
    echo "::error::The test runner ran no TypeScript rule test"
    exit 1
fi

echo "The test runner ran $count TypeScript rule tests, and each passed."
