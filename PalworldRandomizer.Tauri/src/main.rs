//! The desktop host of Palworld Randomizer. It opens the window that tauri.conf.json describes, shows a splash in it
//! and then opens the page, which does the rest, in PalworldRandomizer.DomRenderer/Tauri.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod FileErrorLog;
#[cfg(target_os = "linux")]
mod GtkQuestion;
#[cfg(target_os = "linux")]
mod GtkSplash;
mod IDisk;
mod IErrorLog;
mod IQuestion;
mod ISplash;
#[cfg(not(target_os = "linux"))]
mod NativeQuestion;
mod PageWatch;
#[cfg(not(target_os = "linux"))]
mod SurfaceSplash;
mod SystemDisk;
mod WebViewFolder;

use std::error::Error;
use std::time::{SystemTime, UNIX_EPOCH};

use tauri::image::Image;
use tauri::webview::WebviewBuilder;
use tauri::window::WindowBuilder;
use tauri::{App, LogicalPosition, LogicalSize, Manager};
use tauri_plugin_log::log::{LevelFilter, info};
use tauri_plugin_log::{Target, TargetKind};

use crate::FileErrorLog::FileErrorLog as ErrorLog;
#[cfg(target_os = "linux")]
use crate::GtkQuestion::GtkQuestion as Question;
#[cfg(target_os = "linux")]
use crate::GtkSplash::GtkSplash as Splash;
#[cfg(not(target_os = "linux"))]
use crate::NativeQuestion::NativeQuestion as Question;
#[cfg(not(target_os = "linux"))]
use crate::SurfaceSplash::SurfaceSplash as Splash;

/// The folder in the app's data folder that holds the folders of the web views.
const _webViewFolders: &str = "WebView";

/// The icon and the name of the app on the color that the window has at first.
static _splashPicture: Image<'static> = tauri::include_image!("Pictures/splash.png");

/// Opens the window with the splash and then its web view, outside of the window, so that it does not cover the splash
/// before the page is ready. GTK would also stand still for half a second if it had to draw a page without a picture.
/// The web view keeps its data in a folder that no other one uses. Logs the time at which the splash shows, in
/// milliseconds since 1970, as the page logs the phases after it.
fn OpenWindow(app: &App, splash: &impl ISplash::ISplash, disk: &impl IDisk::IDisk) -> Result<(), Box<dyn Error>> {
    let folders = app.path().app_local_data_dir()?.join(_webViewFolders);

    for config in &app.config().app.windows {
        let window = WindowBuilder::from_config(app, config)?.build()?;
        window.show()?;
        splash.Show(&window, &_splashPicture)?;
        let shown = SystemTime::now().duration_since(UNIX_EPOCH)?.as_millis();
        info!("Phase SplashShown {shown}");
        let folder = WebViewFolder::FreeFolder(disk, &folders);
        let page = WebviewBuilder::from_config(config).data_directory(folder);
        let outside = LogicalPosition::new(config.width, 0.0_f64);
        window.add_child(page, outside, LogicalSize::new(config.width, config.height))?;
    }

    Ok(())
}

/// Opens the window and watches its page. Watches none on Windows without WebView2, where Tauri shows a message that
/// says so and waits until the user closes it.
fn Start(app: &App) -> Result<(), Box<dyn Error>> {
    if tauri::webview_version().is_ok() {
        let handle = app.handle().clone();
        PageWatch::WatchPage(handle.clone(), Question, ErrorLog { _app: handle });
    }

    OpenWindow(app, &Splash, &SystemDisk::SystemDisk)
}

/// Opens the window with the plugins through which its page starts the app's process and writes to the standard output.
fn main() -> tauri::Result<()> {
    // A window of Wayland cannot place itself, so that a drag of the page could not move it. A Wayland session offers
    // X11 too.
    #[cfg(target_os = "linux")]
    gtk::gdk::set_allowed_backends("x11,wayland");
    let log = tauri_plugin_log::Builder::new()
        .clear_format()
        .level(LevelFilter::Info)
        .targets([Target::new(TargetKind::Stdout)])
        .build();
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        // With these three the page installs .NET, or shows the user where to get it.
        .plugin(tauri_plugin_fs::init())
        .plugin(tauri_plugin_http::init())
        .plugin(tauri_plugin_opener::Builder::new().open_js_links_on_click(false).build())
        .plugin(log)
        .setup(|app| Start(app));
    #[cfg(target_os = "macos")]
    let app = app.on_web_content_process_terminate(|page| {
        let handle = page.app_handle().clone();
        PageWatch::LoadAgain(page, &ErrorLog { _app: handle });
    });
    app.run(tauri::generate_context!())
}