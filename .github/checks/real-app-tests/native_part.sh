# Usage: bash .github/checks/real-app-tests/native_part.sh <folder>
# Compiles the native part of the tests of the real app for the system on which this runs, and puts its files into the
# folder under the names by which the tests start them. On Linux it needs the headers of WebKitGTK.
set -euo pipefail
folder=$1
compiled=$PWD/.build/native-part-crates
mkdir -p "$folder"
# Cargo reads the settings of the crate only in its folder.
(cd "$(dirname "$0")/native" && cargo build --release --locked --target-dir "$compiled")
built=$compiled/release

case $(uname -s) in
    Linux)
        cp "$built/libNativePart.so" "$folder/Probe.so"
        cp "$built/Helper" "$folder/DragSource"
        ;;
    Darwin)
        cp "$built/libNativePart.dylib" "$folder/MacProbe.dylib"
        cp "$built/Helper" "$folder/DragSource"
        cp "$built/Helper" "$folder/SafariHelper"
        ;;
    *)
        cp "$built/Helper.exe" "$folder"
        ;;
esac