# Usage: bash .github/checks/typescript_rules.sh, in the job typescript-tests of tests.yml, which installs the npm
# packages of PalworldRandomizer.DomRenderer first. Runs the tests of the TypeScript lint rules, Lint/Tests/*.test.ts,
# as node_tests.sh says. Fails when a test fails.
set -euo pipefail
source .github/checks/npm_folder.sh
source .github/checks/node_tests.sh
cd "$renderer"
node --version
run_node_tests Lint Lint/Tests/*.test.ts
