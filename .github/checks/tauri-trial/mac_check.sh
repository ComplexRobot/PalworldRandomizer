# Usage: bash .github/checks/tauri-trial/mac_check.sh
# Checks the Rust code of the desktop host for macOS on Linux, with an empty page, without linking it.
set -euo pipefail
page=.build/Release/PalworldRandomizer.AppProcess/obj/page
mkdir -p "$page"
cp PalworldRandomizer.DomRenderer/Page/index.html "$page"
rustup target add aarch64-apple-darwin
# A check links nothing, so an empty object stands for the one Objective-C file of a dependency.
compiler="$RUNNER_TEMP/empty-object"
printf '#!/bin/bash\nwhile (($# > 0)); do if [[ $1 == -o ]]; then gcc -c -x c /dev/null -o "$2"; fi; shift; done\n' > "$compiler"
chmod +x "$compiler"
export CC_aarch64_apple_darwin="$compiler" AR_aarch64_apple_darwin=true
cd PalworldRandomizer.Tauri
cargo check --locked --release --target aarch64-apple-darwin
