# Usage: bash .github/checks/desktop_publish_base.sh <Windows, Linux or macOS> <folder>
# Publishes the desktop app of the base commit, which desktop_speed.py compares the app with, in a worktree at the
# folder, through the desktop_publish.sh of the base commit itself. The base commit is the first parent of the commit
# that is checked out, and is fetched when the checkout lacks it. For a pull request, whose checked-out commit is the
# merge of it into its base branch, that is the commit of the base branch, and for a push the commit before it. Prints
# the base commit, and fails when the checked-out commit has no parent or the base commit cannot be fetched or
# published. Hands the path of the published executable, the one file in the system's folder beside the app's process,
# to the later steps in the variable BASE_APP.
set -euo pipefail

# Prints the message as an error annotation and fails.
fail() {
    echo "::error::The start speed has no base to compare with: $1"
    exit 1
}

head=$(git rev-parse HEAD)

if ! git rev-parse --quiet --verify "$head^1" > /dev/null; then
    git fetch --no-tags --depth=2 origin "$head" || fail "the parent of $head could not be fetched."
fi

base=$(git rev-parse --verify "$head^1") || fail "$head has no parent."
echo "The base commit is $(git log -1 --format='%H, %s' "$base")."
git worktree add --detach "$2" "$base" || fail "the base commit $base could not be checked out."
cd "$2"
bash .github/checks/desktop_publish.sh "$1" || fail "the desktop app of the base commit $base could not be published."
app=$(compgen -G ".publish/Tauri/$1/*" | grep -Fv ".AppProcess")
echo "BASE_APP=$2/$app" >> "$GITHUB_ENV"
