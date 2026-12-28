# Usage: bash .github/checks/browser_publish_base.sh <worktree folder> <app folder>
# Provides the browser app that browser_speed.py compares the app with, in the app folder, as provide_base_app of
# base_app.sh says. Hands the SHA of its commit to the later steps in the variable BASE_COMMIT.
set -euo pipefail
source .github/checks/base_app.sh
publish="$PWD/.github/checks/browser_publish.sh"

# Publishes the browser app of the worktree in the first argument as the checkout publishes its own.
publish_in() {
    (cd "$1" && bash "$publish")
}

provide_base_app "$1" .publish/Browser "$2"
