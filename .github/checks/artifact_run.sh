# Usage: bash .github/checks/artifact_run.sh <name>, with GH_TOKEN, which must be able to read the artifacts.
# Prints the ID of the newest run of this repo that holds an artifact with the name. Prints nothing when no run does,
# leaves out the artifacts that expired and takes none from a fork.
set -euo pipefail
gh api "repos/$GITHUB_REPOSITORY/actions/artifacts?name=$1" --jq 'first(.artifacts[] | select(.expired | not)
    | .workflow_run | select(.head_repository_id == .repository_id) | .id // empty)'
