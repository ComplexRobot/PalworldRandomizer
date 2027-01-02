# Usage: bash .github/checks/run_apart.sh <command>...
# Runs the command in a checkout of its own of the commit that is checked out, which the first call makes. So a build in
# it changes no file of one that runs in this checkout.
set -euo pipefail
apart=.build/apart

if [[ ! -d "$apart" ]]; then
    git worktree add --quiet --detach "$apart" HEAD
fi

cd "$apart"
"$@"
