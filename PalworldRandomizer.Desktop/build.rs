//! Hands Tauri its configuration.

/// Has Cargo build the host anew when a file of the page changed, which Tauri does not do itself.
fn main() {
    println!("cargo:rerun-if-changed=../.build/Release/PalworldRandomizer.Desktop/obj/page");
    tauri_build::build();
}