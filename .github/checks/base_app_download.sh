# Usage: bash .github/checks/base_app_download.sh <desktop-app or browser-app> <folder>, on a runner of GitHub in a
# checkout that holds the parent of its commit, with GH_TOKEN, which must be able to read the artifacts.
# Downloads the desktop or the browser app that the app is compared with into the folder: that of the base commit, the
# first parent, or else that of the newest of the commits before it, up to commit_count with the base commit, that an
# earlier run built. The name of the artifact with an app starts with the first argument and holds the version of the
# runner's image, which has the build tools, and the Git tree of the commit, which has the files. So the apps from the
# same files and tools have one name in all runs, whether a run built the app of its pull request or that of its base
# commit. Writes the SHA of the commit whose app it downloaded to the file <folder>.commit. Sets the outputs app and
# base, the names for the apps of the checked-out commit and of the base commit, and found to yes after the download.
# Passes without an artifact. Makes the folder only once the whole app is there, because base_app.sh takes the folder
# for a whole app. The downloads end as time_limit.sh says.
set -euo pipefail
source "$(dirname "$0")/time_limit.sh"
commit_count=10
names="$1-$ImageOS-$ImageVersion"
folder=$2

# Lies beside the folder, so that it can take its name. The job uploads each file whose name starts with that of the
# folder, so this name starts otherwise.
part="$(dirname "$folder")/part-of-$(basename "$folder")"
app=$(git rev-parse --verify "HEAD^{tree}")
base=$(git rev-parse --verify "HEAD^1^{tree}")
base_commit=$(git rev-parse --verify HEAD^1)
printf '%s\n' "app=$names-$app" "base=$names-$base" >> "$GITHUB_OUTPUT"
commits=$(limited gh api "repos/$GITHUB_REPOSITORY/commits?sha=$base_commit&per_page=$commit_count" \
    --jq '.[] | "\(.sha) \(.commit.tree.sha)"')

while read -r commit tree; do
    run=$(limited bash "$(dirname "$0")/artifact_run.sh" "$names-$tree")

    if [[ -n "$run" ]]; then
        rm -rf "$part" "$folder"
        limited gh run download "$run" --repo "$GITHUB_REPOSITORY" --name "$names-$tree" --dir "$part"
        chmod +x "$part"/*
        echo "$commit" > "$folder.commit"

        # Written before the folder gets its name, because without it the job uploads the app there as that of the base
        # commit, also when it is the app of an earlier one.
        echo "found=yes" >> "$GITHUB_OUTPUT"
        mv "$part" "$folder"
        echo "Downloaded the app of commit $commit, $names-$tree, from run $run."
        exit
    fi

    echo "No run holds the app of commit $commit as $names-$tree."
done <<< "$commits"

echo "None of these commits has an app."
