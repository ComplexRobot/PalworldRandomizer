# Usage: bash .github/checks/tauri-trial/mac_check.sh
# Checks the Rust code of the desktop host for macOS on Linux, with an empty page, without linking it.
set -euo pipefail
page=.build/Release/PalworldRandomizer.AppProcess/obj/page
mkdir -p "$page"
cp PalworldRandomizer.DomRenderer/Page/index.html "$page"
rustup target add aarch64-apple-darwin
cd PalworldRandomizer.Tauri
cargo check --locked --release --target aarch64-apple-darwin
