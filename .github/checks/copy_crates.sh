# Usage: bash .github/checks/copy_crates.sh <folder>...
# Gives each folder the crates that Cargo compiled for the desktop app, so that other runs of Cargo can work there while
# the publish goes on in its own folder, which Cargo locks. Leaves out what belongs to the app itself, because the
# publish may be writing it. On macOS a copy shares the storage until one of the two changes. Without a copy, Cargo
# compiles the crates in that folder again.
set -euo pipefail
compiled=$(< .github/checks/CargoFolder.txt)

for folder in "$@"; do
    mkdir -p "$folder"

    if ! cp -cRp "$compiled/release" "$folder"; then
        rm -rf "$folder"
        echo "The compiled crates could not be copied to $folder, so Cargo compiles them again."
    fi

    mkdir -p "$folder"
    find "$folder" -depth -iname '*palworld*randomizer*' -exec rm -rf {} +
done
