# Sourced by typescript_rules.sh and typescript_checks.sh, for the tests in TypeScript that Node.js runs directly.

# Runs the test files after the first argument, a folder, with the test runner of Node.js, which strips the types itself.
# Writes their TAP summary to <folder>.ts.tap in the runner's temporary folder, which typescript_summaries.py judges. A
# file that runs for over a minute fails.
run_node_tests() {
    node --test --test-timeout=60000 --test-reporter=spec --test-reporter-destination=stdout --test-reporter=tap \
        --test-reporter-destination="$RUNNER_TEMP/$1.ts.tap" "${@:2}"
}
