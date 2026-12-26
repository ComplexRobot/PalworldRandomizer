//! Hands Tauri its configuration.

/// Has Cargo build the host anew when a file of the page changed, which Tauri does not do itself.
fn main() {
    let configuration = if cfg!(debug_assertions) { "Debug" } else { "Release" };
    println!("cargo:rerun-if-changed=../.build/{configuration}/PalworldRandomizer.Desktop/obj/page");
    tauri_build::build();
}