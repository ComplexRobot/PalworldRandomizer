# Usage: bash .github/checks/text_list.sh, in a checkout.
# Lists the tracked files that .gitattributes declares text in files.txt in RUNNER_TEMP, for the checks that read it.
set -euo pipefail
git ls-files -z ':(attr:text)' > "$RUNNER_TEMP/files.txt"
