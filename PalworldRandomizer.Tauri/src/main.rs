//! The desktop host of Palworld Randomizer. It opens the window that tauri.conf.json describes, shows a splash in it
//! and then opens the page, which does the rest, in PalworldRandomizer.DomRenderer/Tauri.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod FileErrorLog;
#[cfg(target_os = "linux")]
mod GtkEdges;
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

use crate::FileErrorLog::FileErrorLog as ErrorLog;
#[cfg(target_os = "linux")]
use crate::GtkQuestion::GtkQuestion as Question;
#[cfg(target_os = "linux")]
use crate::GtkSplash::GtkSplash as Splash;
#[cfg(not(target_os = "linux"))]
use crate::NativeQuestion::NativeQuestion as Question;
#[cfg(not(target_os = "linux"))]
use crate::SurfaceSplash::SurfaceSplash as Splash;
use std::error::Error;
use std::path::Path;
use std::sync::Arc;
use std::time::{SystemTime, UNIX_EPOCH};
use tauri::image::Image;
use tauri::utils::config::WindowConfig;
use tauri::webview::WebviewBuilder;
use tauri::window::WindowBuilder;
use tauri::{App, LogicalPosition, LogicalSize, Manager, Theme, Window, WindowEvent};
use tauri_plugin_log::log::{LevelFilter, info};
use tauri_plugin_log::{Target, TargetKind};

/// The folder in the app's data folder that holds the folders of the web views.
const _webViewFolders: &str = "WebView";

/// Whether the window has the frame of the system, with its buttons over the page and its shadow. On the other systems
/// the page draws the buttons.
const _hasSystemFrame: bool = cfg!(target_os = "macos");

/// The icon and the name of the app on the color that the window has at first.
static _splashPicture: Image<'static> = tauri::include_image!("Pictures/Splash.png");

/// Opens the window with the splash. Logs the time at which the splash shows, in milliseconds since 1970, as the page
/// logs the phases after it.
fn OpenWindow(app: &App, config: &WindowConfig, splash: &impl ISplash::ISplash) -> Result<Window, Box<dyn Error>> {
    // The page is dark, and so are the buttons and the title bar of macOS with this theme.
    let theme = _hasSystemFrame.then_some(Theme::Dark);
    let builder = WindowBuilder::from_config(app, config)?.theme(theme);
    let window = builder.decorations(_hasSystemFrame).shadow(_hasSystemFrame).build()?;
    window.show()?;
    splash.Show(&window, &_splashPicture)?;
    let shown = SystemTime::now().duration_since(UNIX_EPOCH)?.as_millis();
    info!("Phase SplashShown {shown}");
    Ok(window)
}

/// Opens the web view with its data in the folder. It lies outside of the window, so that it does not cover the splash
/// before the page is ready. GTK would also stand still for half a second if it had to draw a page without a picture.
fn OpenPage(window: &Window, config: &WindowConfig, folder: &Path) -> tauri::Result<()> {
    let page = WebviewBuilder::from_config(config).data_directory(folder.to_path_buf());
    let outside = LogicalPosition::new(config.width, 0.0_f64);
    window.add_child(page, outside, LogicalSize::new(config.width, config.height))?;
    #[cfg(target_os = "linux")]
    window.webviews().iter().try_for_each(GtkEdges::Watch)?;
    Ok(())
}

/// Opens the window and its page, and watches the page. Watches none on Windows without WebView2, where Tauri shows a
/// message that says so and waits until the user closes it. The watch starts once the folder of the web view is free,
/// so that the wait for the folder takes no time from the start of the page. The folder is free for the next app as
/// soon as the window is gone.
fn Start(app: &App) -> Result<(), Box<dyn Error>> {
    let folders = app.path().app_local_data_dir()?.join(_webViewFolders);
    let handle = app.handle();
    let log = ErrorLog { _app: handle.clone() };

    for config in &app.config().app.windows {
        let window = OpenWindow(app, config, &Splash)?;
        let folder = Arc::new(WebViewFolder::WebViewFolder::Take(
            &SystemDisk::SystemDisk,
            &log,
            &folders,
        )?);
        let closedFolder = Arc::clone(&folder);
        window.on_window_event(move |event| {
            if matches!(event, WindowEvent::Destroyed) {
                closedFolder.Release();
            }
        });

        if tauri::webview_version().is_ok() {
            let watchLog = ErrorLog { _app: handle.clone() };
            PageWatch::WatchPage(handle.clone(), Question, watchLog, Arc::clone(&folder));
        }

        OpenPage(&window, config, folder.Path())?;
    }

    Ok(())
}

/// Opens the window with the plugins through which its page starts the app's process and writes to the standard output,
/// and with the one through which it tells Windows 11 where it draws the maximize button.
fn main() -> tauri::Result<()> {
    // A window of Wayland cannot place itself, so the page could not move it to the pointer at the start of a drag. A
    // Wayland session offers X11 too.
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
        .plugin(tauri_plugin_snap_layout::init().build())
        .setup(|app| Start(app));
    #[cfg(target_os = "macos")]
    let app = app.on_web_content_process_terminate(|page| {
        let handle = page.app_handle().clone();
        PageWatch::LoadAgain(page, &ErrorLog { _app: handle });
    });
    app.run(tauri::generate_context!())
}