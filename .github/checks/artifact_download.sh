# Usage: bash .github/checks/artifact_download.sh <name> <folder>, with GH_TOKEN, which must be able to read the
# artifacts.
# Downloads the files of the artifact with the name into the folder, from the newest run of this repo that holds one.
# Passes when no run does, and then makes no folder.
set -euo pipefail
name=$1
folder=$2
run=$(bash "$(dirname "$0")/artifact_run.sh" "$name")

if [[ -z "$run" ]]; then
    echo "No run holds the artifact $name."
    exit
fi

gh run download "$run" --repo "$GITHUB_REPOSITORY" --name "$name" --dir "$folder"
echo "Downloaded the artifact $name from run $run:"
ls -l "$folder"
