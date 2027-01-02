# Usage: bash downloads.sh <folder for the crates> <folder for the app> <file>, in the checkout of a head on a Mac, with
# GH_TOKEN, which may only read, and the variables of GitHub Actions in the environment.
# Gets the compiled crates and the app of the base commit side by side, and sets the outputs of desktop_crates.sh and
# base_app_download.sh. Makes the file once both have ended, also when one of them failed. The tests compile the crates
# and build the app of the base commit when these do not arrive.
set -uo pipefail
checks="$(dirname "$0")/.."
bash "$checks/desktop_crates.sh" download "$1" &

# base_app.sh takes the folder for a whole app, so a failed download must leave none.
{ bash "$checks/base_app_download.sh" desktop-app "$2" || rm -rf "$2" "$2.commit"; } &
wait
touch "$3"
