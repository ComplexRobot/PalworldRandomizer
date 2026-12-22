//! The desktop host of Palworld Randomizer. It opens the window that tauri.conf.json describes, and the page in it does
//! the rest, in PalworldRandomizer.DomRenderer/Tauri.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri_plugin_log::{Target, TargetKind};

/// Opens the window with the plugins through which its page starts the app's process and writes to the standard output.
fn main() {
    // A window of Wayland cannot place itself, so that a drag of the page could not move it. A Wayland session offers
    // X11 too.
    #[cfg(target_os = "linux")]
    gtk::gdk::set_allowed_backends("x11,wayland");
    let output = Target::new(TargetKind::Stdout);
    let log = tauri_plugin_log::Builder::new().clear_format().targets([output]).build();
    tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        .plugin(log)
        .run(tauri::generate_context!())
        .expect("The desktop host did not start.");
}
