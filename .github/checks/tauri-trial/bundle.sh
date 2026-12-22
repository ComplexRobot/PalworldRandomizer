# Usage: bash .github/checks/tauri-trial/bundle.sh <Windows, Linux or macOS>
# Packs the hosts that build.sh published with .NET inside with Tauri's own command line into the system's installers,
# prints their sizes and copies them into the folder bundles. An installer that Tauri cannot make is a warning.
set -uo pipefail
root=$PWD

case "$1" in
    Windows) triple=x86_64-pc-windows-msvc.exe forms=(nsis) root=$(cygpath -m "$PWD") ;;
    Linux) triple=x86_64-unknown-linux-gnu forms=(deb appimage) ;;
    macOS) triple=aarch64-apple-darwin forms=(app dmg) ;;
esac

extension=""

if [[ "$1" == Windows ]]; then
    extension=.exe
fi

mkdir -p .build/sidecar bundles
cp ".publish/Tauri/app-inside/PalworldRandomizer.AppProcess$extension" \
    ".build/sidecar/PalworldRandomizer.AppProcess-$triple"
export CARGO_TARGET_DIR="$root/.build/Release/PalworldRandomizer.AppProcess/obj/cargo"
# The strip of linuxdeploy cuts the .NET files off a single-file program, and the machine has no FUSE.
export NO_STRIP=true APPIMAGE_EXTRACT_AND_RUN=1
cd PalworldRandomizer.Tauri || exit 1

for form in "${forms[@]}"; do
    started=$SECONDS
    npx --yes @tauri-apps/cli@2 build --config tauri.bundle.json --bundles "$form" ||
        echo "::warning::Bundle: Tauri made no $form."
    echo "TIME bundle $form: $((SECONDS - started)) s"
done

find "$CARGO_TARGET_DIR/release/bundle" -maxdepth 2 -type f -size +1M -exec cp {} "$root/bundles/" \;
find "$CARGO_TARGET_DIR/release/bundle/macos" -maxdepth 1 -name '*.app' -exec cp -R {} "$root/bundles/" \; 2> /dev/null
cd "$root" || exit 1
echo "BUNDLES in bytes:"
find bundles -type f -exec wc -c {} +
tar -cf bundles.tar bundles
