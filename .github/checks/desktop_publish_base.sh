# Usage: bash .github/checks/desktop_publish_base.sh <Windows, Linux or macOS> <worktree folder> <app folder>
# Provides the desktop app that desktop_speed.py compares the app with, in the app folder. Takes the one that
# desktop_base_download.sh downloaded there, of the commit that the file <app folder>.commit names. Without it,
# publishes the app of the base commit in a worktree at the worktree folder, through the desktop_publish.sh of that
# commit itself, and moves it to the app folder once that passed. The base commit is the first parent of the commit that
# is checked out. For a pull request, whose checked-out commit is the merge of it into its base branch, that is the
# commit of the base branch, and for a push the commit before it. Prints the base commit, and fails when the checkout
# does not hold it or it cannot be published. Hands the path of the published executable to the later steps in the
# variable BASE_APP, and the SHA of its commit in BASE_COMMIT. An older base commit publishes into a folder below Tauri
# and puts the app's process beside the executable.
set -euo pipefail

# Prints the message as an error annotation and fails.
fail() {
    echo "::error::The start speed has no base to compare with: $1"
    exit 1
}

base=$(git rev-parse --verify HEAD^1) || fail "the checkout does not hold the parent of its commit."
echo "The base commit is $(git log -1 --format='%H, %s' "$base")."

if [[ -d "$3" ]]; then
    echo "An earlier run built the app to compare with."
else
    git worktree add --detach "$2" "$base" || fail "the base commit $base could not be checked out."
    # Cargo finds the crates that it compiled for this checkout and compiles only the app itself.
    cargo=$(< .github/checks/CargoFolder.txt)
    mkdir -p "$2/$cargo"

    if ! cp -a "$cargo/." "$2/$cargo"; then
        rm -rf "$2/$cargo"
        echo "The compiled crates could not be copied, so Cargo compiles them again."
    fi

    (cd "$2" && bash .github/checks/desktop_publish.sh "$1") ||
        fail "the desktop app of the base commit $base could not be published."
    mv "$(ls -d "$2/.publish/$1" "$2/.publish/Tauri/$1" 2> /dev/null)" "$3"
fi

commit="$base"

if [[ -f "$3.commit" ]]; then
    commit=$(< "$3.commit")
fi

echo "The start is compared with that of the app of commit $commit."
ls -l "$3"
app=$(compgen -G "$3/*" | grep -Fv ".AppProcess")
printf '%s\n' "BASE_APP=$app" "BASE_COMMIT=$commit" >> "$GITHUB_ENV"
