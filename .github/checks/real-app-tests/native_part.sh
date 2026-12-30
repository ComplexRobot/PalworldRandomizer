# Usage: bash .github/checks/real-app-tests/native_part.sh <folder>
# Compiles the native part of the tests of the real app for the system on which this runs, and puts its files into the
# folder under the names by which the tests start them. On Linux it needs the headers of WebKitGTK. On a Mac with an
# Apple chip it needs the Rust target x86_64-apple-darwin too, because Safari runs on Intel Macs.
set -euo pipefail
folder=$1
crate=$(dirname "$0")/native
compiled=$PWD/.build/native-part-crates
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
        cp "$built/libNativePart.dylib" "$folder/MacProbe.dylib"
        intel=x86_64-apple-darwin
        (cd "$crate" && cargo build --release --locked --bin Helper --target "$intel" --target-dir "$compiled")
        lipo -create -output "$folder/DragSource" "$built/Helper" "$compiled/$intel/release/Helper"
        cp "$folder/DragSource" "$folder/SafariHelper"
        ;;
    *)
        cp "$built/Helper.exe" "$folder"
        ;;
esac