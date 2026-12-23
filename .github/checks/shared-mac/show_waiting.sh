# Usage: bash .github/checks/shared-mac/show_waiting.sh, in tests.yml, with GH_TOKEN, GH_REPO and HEAD, the head commit
# of the pull request, in the environment.
# Shows the check Checks on macOS as waiting on a head that does not show it yet, so that no run of the other tests ends
# before the check stands in the list. The scripts of the shared Mac write it from then on.
set -euo pipefail
check="Checks on macOS"
shown="$(gh api "repos/$GH_REPO/commits/$HEAD/status" --jq ".statuses[] | select(.context == \"$check\") | .state")"

if [[ -n "$shown" ]]; then
    echo "$check already stands at $HEAD: $shown."
    exit
fi

gh api -X POST "repos/$GH_REPO/statuses/$HEAD" --silent -f state=pending -f context="$check" \
    -f description="Waits for a Mac, while the other tests run"
echo "$check now stands at $HEAD and waits."
