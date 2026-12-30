# Usage: bash .github/checks/real-app-tests/native_part.sh <folder>
# Compiles the native part of the tests of the real app for the system on which this runs, and puts its files into the
# folder under the names by which the tests start them. On Linux it needs the headers of WebKitGTK. What Cargo compiles
# lies in the folder that desktop_crates.sh packs, so that the shared Mac keeps it for the next pull request.
set -euo pipefail
folder=$1
crate=$(dirname "$0")/native
compiled=$PWD/$(< "$(dirname "$0")/../CargoFolder.txt")/native-part
mkdir -p "$folder"
# Cargo reads the settings of the crate only in its folder.
(cd "$crate" && cargo build --release --locked --target-dir "$compiled")
built=$compiled/release

case $(uname -s) in
    Linux)
        cp "$built/libNativePart.so" "$folder/Probe.so"
        cp "$built/Helper" "$folder/DragSource"
        ;;
    Darwin)
        cp "$built/Helper" "$folder/DragSource"
        cp "$built/Helper" "$folder/SafariHelper"
        cp "$built/libNativePart.dylib" "$folder/MacProbe.dylib"
        ;;
    *)
        cp "$built/Helper.exe" "$folder"
        ;;
esac