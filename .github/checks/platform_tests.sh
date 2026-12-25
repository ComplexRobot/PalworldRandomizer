# Usage: bash .github/checks/platform_tests.sh
# Runs the tests of the platform tests' Python code on fakes with the runner's python3: the driver contract's tests,
# contract_*.py, then the shared cases' tests, cases_*.py. Both runs happen also when the first fails, so that one
# job shows every failure, and the script fails when either run fails or finds no test.
set -euo pipefail
status=0

for pattern in 'contract_*.py' 'cases_*.py'; do
    python3 -B -W error -m unittest discover -v -s .github/checks/platform-tests -p "$pattern" || status=1
done

exit "$status"
