# Usage: bash .github/checks/desktop_base_download.sh <folder>, on a runner of GitHub in a checkout that holds the
# parent of its commit, with GH_TOKEN, which must be able to read the artifacts.
# Downloads the desktop app of the base commit, the first parent, into the folder from an earlier run that built it. The
# name of the artifact with an app holds the version of the runner's image, which has the build tools, and the Git tree
# of the commit, which has the files. So the apps from the same files and tools have one name in all runs, whether a run
# built the app of its pull request or that of its base commit. Takes no artifact from a fork. Sets the outputs app and
# base, the names for the apps of the checked-out commit and of the base commit, and found to yes after the download.
# Passes without an artifact and then makes no folder.
set -euo pipefail

# Prints the name of the artifact with the desktop app of the commit.
artifact_name() {
    local tree
    tree=$(git rev-parse --verify "$1^{tree}") && echo "desktop-app-$ImageOS-$ImageVersion-$tree"
}

app=$(artifact_name HEAD)
base=$(artifact_name HEAD^1)
printf '%s\n' "app=$app" "base=$base" >> "$GITHUB_OUTPUT"
run=$(gh api "repos/$GITHUB_REPOSITORY/actions/artifacts?name=$base" --jq 'first(.artifacts[] | select(.expired | not)
    | .workflow_run | select(.head_repository_id == .repository_id) | .id // empty)')

if [[ -z "$run" ]]; then
    echo "No run holds the app of the base commit as $base."
    exit
fi

gh run download "$run" --repo "$GITHUB_REPOSITORY" --name "$base" --dir "$1"
chmod +x "$1"/*
echo "found=yes" >> "$GITHUB_OUTPUT"
echo "Downloaded the app of the base commit, $base, from run $run."
