# Sourced by desktop_publish_base.sh and browser_publish_base.sh, which provide the app that the start of the app is
# compared with. Each defines publish_in, which publishes the app of the worktree in its first argument.

# Prints the message as an error annotation and fails.
fail() {
    echo "::error::The start speed has no base to compare with: $1"
    exit 1
}

# provide_base_app <worktree folder> <published folder> <app folder>
# Provides the app in the app folder. Takes the one that base_app_download.sh downloaded there, of the commit that the
# file <app folder>.commit names. Without it, publishes the app of the base commit in a worktree at the worktree folder
# with publish_in, and moves the published folder of that worktree to the app folder once that passed. The base commit
# is the first parent of the commit that is checked out. For a pull request, whose checked-out commit is the merge of it
# into its base branch, that is the commit of the base branch, and for a push the commit before it. Prints the base
# commit, and fails when the checkout does not hold it or it cannot be published. Hands the SHA of the commit of the app
# to the later steps in the variable BASE_COMMIT.
provide_base_app() {
    local base commit
    base=$(git rev-parse --verify HEAD^1) || fail "the checkout does not hold the parent of its commit."
    echo "The base commit is $(git log -1 --format='%H, %s' "$base")."

    if [[ -d "$3" ]]; then
        echo "An earlier run built the app to compare with."
    else
        # A download that failed can leave the name of the commit whose app it did not bring.
        rm -f "$3.commit"
        git worktree add --detach "$1" "$base" || fail "the base commit $base could not be checked out."
        publish_in "$1" || fail "the app of the base commit $base could not be published."
        mv "$1/$2" "$3"
    fi

    commit="$base"

    if [[ -f "$3.commit" ]]; then
        commit=$(< "$3.commit")
    fi

    echo "The start is compared with that of the app of commit $commit."
    ls -l "$3"
    echo "BASE_COMMIT=$commit" >> "$GITHUB_ENV"
}
