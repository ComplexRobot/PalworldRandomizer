//! The desktop host of Palworld Randomizer. It opens the window that tauri.conf.json describes, shows a splash in it
//! and then opens the page, which does the rest, in PalworldRandomizer.DomRenderer/Tauri.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

#[cfg(target_os = "linux")]
mod GtkEdges;
#[cfg(target_os = "linux")]
mod GtkQuestion;
#[cfg(target_os = "linux")]
mod GtkSplash;
mod HostLog;
mod IDisk;
mod INotice;
mod IQuestion;
mod ISplash;
#[cfg(not(target_os = "linux"))]
mod NativeQuestion;
mod PageWatch;
#[cfg(not(target_os = "linux"))]
mod SurfaceSplash;
mod SystemDisk;
mod WebViewFolder;

#[cfg(target_os = "linux")]
use crate::GtkQuestion::GtkQuestion as Question;
#[cfg(target_os = "linux")]
use crate::GtkSplash::GtkSplash as Splash;
use crate::IDisk::IDisk as _;
use crate::INotice::INotice as _;
#[cfg(not(target_os = "linux"))]
use crate::NativeQuestion::NativeQuestion as Question;
#[cfg(not(target_os = "linux"))]
use crate::SurfaceSplash::SurfaceSplash as Splash;
use std::error::Error;
use std::path::Path;
use std::time::{SystemTime, UNIX_EPOCH};
use tauri::image::Image;
use tauri::utils::config::WindowConfig;
use tauri::webview::WebviewBuilder;
use tauri::window::WindowBuilder;
use tauri::{App, Listener, LogicalPosition, LogicalSize, Manager, Theme, Window};
use tauri_plugin_log::log::{error, info};

/// The folder in the app's data folder that holds the folders of the web views.
const _webViewFolders: &str = "WebView";

/// The folder in the app's data folder that holds the error log.
const _logs: &str = "Logs";

/// What the user reads above the reason when the start fails.
const _notStarted: &str = "Palworld Randomizer could not start.";

/// Whether the window has the frame of the system, with its buttons over the page and its shadow. On the other systems
/// the page draws the buttons.
const _hasSystemFrame: bool = cfg!(target_os = "macos");

/// How much lower macOS 15 lays the buttons of a window in its title bar than macOS 26, in points.
#[cfg(target_os = "macos")]
const _olderButtonDrop: f64 = 4.0;

/// The icon and the name of the app on the color that the window has at first.
static _splashPicture: Image<'static> = tauri::include_image!("Pictures/Splash.png");

/// The config with the buttons of macOS level with the row of tabs. The position in tauri.conf.json is right for
/// macOS 26. Tauri sets the height of the title bar and the left edges of the buttons from it, but keeps the height at
/// which the system lays the buttons in that bar.
#[cfg(target_os = "macos")]
fn LevelButtons(config: &WindowConfig) -> WindowConfig {
    let mut level = config.clone();
    let isOlder = !objc2::available!(macos = 26.0);

    if isOlder && let Some(position) = &mut level.traffic_light_position {
        position.y -= _olderButtonDrop;
    }

    level
}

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

/// Opens the log, the window and its page, and watches the page. Watches none on Windows without WebView2, where Tauri
/// shows a message that says so and waits until the user closes it. The watch ends when the page does not open.
fn Start(app: &App) -> Result<(), Box<dyn Error>> {
    let data = app.path().app_local_data_dir()?;
    let logs = data.join(_logs);
    let handle = app.handle();
    HostLog::Open(handle, logs.clone())?;
    SystemDisk::SystemDisk.MakeFolder(&logs)?;

    for config in &app.config().app.windows {
        #[cfg(target_os = "macos")]
        let config = &LevelButtons(config);
        let window = OpenWindow(app, config, &Splash)?;
        let folder = WebViewFolder::FreeFolder(&SystemDisk::SystemDisk, &data.join(_webViewFolders))?;
        let hasWebView = tauri::webview_version().is_ok();
        let watch = hasWebView.then(|| PageWatch::WatchPage(handle.clone(), Question));

        if let Err(failure) = OpenPage(&window, config, &folder) {
            watch.into_iter().for_each(|watch| handle.unlisten(watch));
            return Err(failure.into());
        }
    }

    Ok(())
}

/// Whether Tauri has told the user about the failure already, which it does on Windows without WebView2.
fn IsTold(failure: &(dyn Error + 'static)) -> bool {
    let isOfTauri = matches!(failure.downcast_ref::<tauri::Error>(), Some(tauri::Error::Runtime(_)));
    isOfTauri && tauri::webview_version().is_err()
}

/// Starts the app. When that fails, logs why, tells it the user and ends the app.
fn StartOrTell(app: &App) {
    if let Err(failure) = Start(app) {
        error!("{_notStarted} {failure}");

        if !IsTold(failure.as_ref()) {
            Question.Tell(&format!("{_notStarted}\n\n{failure}"));
        }

        app.handle().exit(1);
    }
}

/// Starts the app with the plugins through which its page starts the app's process and tells Windows 11 where it draws
/// the maximize button.
fn main() -> tauri::Result<()> {
    // A window of Wayland cannot place itself, so the page could not move it to the pointer at the start of a drag. A
    // Wayland session offers X11 too.
    #[cfg(target_os = "linux")]
    gtk::gdk::set_allowed_backends("x11,wayland");
    let app = tauri::Builder::default()
        .plugin(tauri_plugin_shell::init())
        // With these three the page keeps its settings and installs .NET, or shows the user where to get it.
        .plugin(tauri_plugin_fs::init())
        .plugin(tauri_plugin_http::init())
        .plugin(tauri_plugin_opener::Builder::new().open_js_links_on_click(false).build())
        .plugin(tauri_plugin_snap_layout::init().build())
        .setup(|app| {
            StartOrTell(app);
            Ok(())
        });
    #[cfg(target_os = "macos")]
    let app = app.on_web_content_process_terminate(PageWatch::LoadAgain);
    app.run(tauri::generate_context!())
}