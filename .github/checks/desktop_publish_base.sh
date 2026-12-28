# Usage: bash .github/checks/desktop_publish_base.sh <Windows, Linux or macOS> <worktree folder> <app folder>
# Provides the desktop app that desktop_speed.py compares the app with, in the app folder, as provide_base_app of
# base_app.sh says. Publishes that of the base commit through the desktop_publish.sh of that commit itself. Hands the
# path of the executable to the later steps in the variable BASE_APP, and the SHA of its commit in BASE_COMMIT.
set -euo pipefail
source .github/checks/base_app.sh
system=$1

# Publishes the desktop app of the worktree in the first argument. Cargo finds the crates that it compiled for this
# checkout and compiles only the app itself.
publish_in() {
    local cargo
    cargo=$(< .github/checks/CargoFolder.txt)
    mkdir -p "$1/$cargo"

    if ! cp -a "$cargo/." "$1/$cargo"; then
        rm -rf "${1:?}/$cargo"
        echo "The compiled crates could not be copied, so Cargo compiles them again."
    fi

    (cd "$1" && bash .github/checks/desktop_publish.sh "$system")
}

provide_base_app "$2" ".publish/$system" "$3"
app=$(compgen -G "$3/*")
echo "BASE_APP=$app" >> "$GITHUB_ENV"
