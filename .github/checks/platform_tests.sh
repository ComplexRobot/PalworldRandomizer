# Usage: bash .github/checks/platform_tests.sh
# Runs the tests of the Python code in platform-tests/, contract_*.py, on fakes with the runner's python3. Fails when a
# test fails and when it finds none.
set -euo pipefail
python3 -B -W error -m unittest discover -v -s .github/checks/platform-tests -p 'contract_*.py'
