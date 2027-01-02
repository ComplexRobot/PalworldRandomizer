//! The desktop host of Palworld Randomizer. It opens the window that tauri.conf.json describes, shows a splash in it
//! and then opens the page of PalworldRandomizer.DomRenderer/Tauri. It writes the file of the app's program, which the
//! page starts, and removes it.
#![windows_subsystem = "windows"]

mod CarriedFiles;
mod DialogFolder;
mod FileFault;
mod FileType;
mod HostLog;
mod ICarriedFiles;
mod IDisk;
mod IFileChooser;
mod IFileLook;
mod INotice;
mod IQuestion;
mod ISplash;
mod IWatchedPage;
#[cfg(target_os = "linux")]
mod Linux;
#[cfg(not(target_os = "linux"))]
mod NativeChooser;
#[cfg(not(target_os = "linux"))]
mod NativeQuestion;
mod PageWatch;
mod ProgramFile;
#[cfg(not(target_os = "linux"))]
mod SurfaceSplash;
mod SystemDisk;
#[cfg(target_os = "macos")]
mod TitleBar;
mod WatchedPage;
mod WebViewFolder;
#[cfg(target_os = "windows")]
mod Windows;

use crate::IDisk::IDisk as _;
use crate::IFileChooser::IFileChooser as _;
use crate::IFileLook::IFileLook as _;
use crate::INotice::INotice as _;
#[cfg(target_os = "linux")]
use crate::Linux::GtkChooser::GtkChooser as Chooser;
#[cfg(target_os = "linux")]
use crate::Linux::GtkQuestion::GtkQuestion as Question;
#[cfg(target_os = "linux")]
use crate::Linux::GtkSplash::GtkSplash as Splash;
#[cfg(target_os = "linux")]
use crate::Linux::WindowDrag;
#[cfg(not(target_os = "linux"))]
use crate::NativeChooser::NativeChooser as Chooser;
#[cfg(not(target_os = "linux"))]
use crate::NativeQuestion::NativeQuestion as Question;
#[cfg(not(target_os = "linux"))]
use crate::SurfaceSplash::SurfaceSplash as Splash;
#[cfg(target_os = "windows")]
use crate::Windows::WindowDrag;
use std::error::Error;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};
use tauri::async_runtime::{channel, spawn_blocking};
use tauri::image::Image;
use tauri::ipc::InvokeError;
use tauri::utils::config::WindowConfig;
use tauri::webview::WebviewBuilder;
use tauri::window::WindowBuilder;
use tauri::{App, AppHandle, Listener, LogicalPosition, LogicalSize, Manager, Theme, Window};
use tauri_plugin_log::log::{error, info};

/// The folder in the app's data folder that holds the folders of the web views.
const _webViewFolders: &str = "WebView";

/// The folder in the app's data folder that holds the error log.
const _logs: &str = "Logs";

/// What the user reads above the reason when the start fails.
const _notStarted: &str = "Palworld Randomizer could not start.";

/// What the page hears when the dialog for a file ended without an answer. The log holds the reason.
const _noDialog: &str = "The dialog for the file did not open.";

/// Whether the window has the frame of the system, with its buttons over the page and its shadow. On the other systems
/// the page draws the buttons.
const _hasSystemFrame: bool = cfg!(target_os = "macos");

/// The icon and the name of the app on the color that the window has at first.
static _splashPicture: Image<'static> = tauri::include_image!("Pictures/Splash.png");

/// Opens the window with the splash. Logs the time at which the splash shows, in milliseconds since 1970, as the page
/// logs the phases after it. On macOS, keeps the title bar from dragging the window.
fn OpenWindow(app: &App, config: &WindowConfig, splash: &impl ISplash::ISplash) -> Result<Window, Box<dyn Error>> {
    // The page is dark, and so are the buttons and the title bar of macOS with this theme.
    let theme = _hasSystemFrame.then_some(Theme::Dark);
    let builder = WindowBuilder::from_config(app, config)?.theme(theme);
    let window = builder.decorations(_hasSystemFrame).shadow(_hasSystemFrame).build()?;
    window.show()?;
    splash.Show(&window, &_splashPicture)?;
    let shown = SystemTime::now().duration_since(UNIX_EPOCH)?.as_millis();
    info!("Phase SplashShown {shown}");
    #[cfg(target_os = "macos")]
    TitleBar::LeaveDragsToPage()?;
    Ok(window)
}

/// Opens the web view with its data in the folder. It lies outside of the window, so that it does not cover the splash
/// before the page is ready. GTK would also stand still for half a second if it had to draw a page without a picture.
fn OpenPage(window: &Window, config: &WindowConfig, folder: &Path) -> tauri::Result<()> {
    let page = WebviewBuilder::from_config(config).data_directory(folder.to_path_buf());
    let outside = LogicalPosition::new(config.width, 0.0_f64);
    window.add_child(page, outside, LogicalSize::new(config.width, config.height))?;
    #[cfg(target_os = "linux")]
    window.webviews().iter().try_for_each(Linux::GtkEdges::Watch)?;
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
        let window = OpenWindow(app, config, &Splash)?;
        let folder = WebViewFolder::FreeFolder(&SystemDisk::SystemDisk, &data.join(_webViewFolders))?;
        let hasWebView = tauri::webview_version().is_ok();
        let watch = hasWebView.then(|| WatchedPage::WatchPage(handle.clone(), Question));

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

/// Writes the file of the app's program when the exe carries one and the file is missing. Returns the path that the
/// file of each other version of the app has or had, which the app no longer needs. The page calls this. It runs on a
/// thread that is meant for waiting, because a virus scanner can hold the file for some seconds.
#[tauri::command]
async fn ProvideProgram(app: AppHandle) -> Result<Vec<PathBuf>, InvokeError> {
    let data = app.path().app_local_data_dir()?;
    let provided = spawn_blocking(move || {
        ProgramFile::Provide(&app, &SystemDisk::SystemDisk, &data).map_err(|failure| failure.to_string())
    });
    Ok(provided.await??)
}

/// Removes that file, so that the next start writes it again. Logs why when that fails. The page calls this too.
#[tauri::command(async)]
fn RemoveProgram(app: AppHandle) {
    let data = app.path().app_local_data_dir().map_err(Box::<dyn Error>::from);

    if let Err(failure) = data.and_then(|data| ProgramFile::Remove(&app, &SystemDisk::SystemDisk, &data)) {
        error!("{failure}");
    }
}

/// Has the system move the window with the pointer if the left button is down, and returns whether it is. The pressed
/// place, in shares of the width and the height of the window, then lies under the pointer. The page calls this. It
/// runs on the main thread, so that the app handles no event between the look at the button and the start.
#[cfg(not(target_os = "macos"))]
#[tauri::command]
fn StartDrag(window: Window, across: f64, down: f64) -> tauri::Result<bool> {
    WindowDrag::Start(&window, across, down)
}

/// Has the user choose a file in a dialog over the window, and returns its path, or none when the user cancels. The
/// dialog has the title and shows the files of the first type at first. It starts in the folder of the present file, or
/// in the present path when that is a folder. When the drive does not answer soon, it starts where the system chooses,
/// because the dialog of Windows shows only once its folder has answered. The page calls this. The main thread only
/// opens the dialog, so that the page and the window go on meanwhile.
#[tauri::command]
async fn ChooseFile(
    window: Window,
    title: String,
    types: Vec<FileType::FileType>,
    present: Option<PathBuf>,
) -> Result<Option<PathBuf>, InvokeError> {
    let look = move || present.and_then(|path| DialogFolder::FindFolder(SystemDisk::SystemDisk, path));
    let folder = spawn_blocking(look).await?;
    let (sender, mut chosen) = channel(1);
    let answer = move |path: Option<PathBuf>| {
        if let Err(failure) = sender.try_send(path) {
            error!("{failure}");
        }
    };
    let owner = window.clone();
    window.run_on_main_thread(move || {
        if let Err(failure) = Chooser.Open(&owner, &title, &types, folder.as_deref(), answer) {
            error!("{failure}");
        }
    })?;
    Ok(chosen.recv().await.ok_or(_noDialog)?)
}

/// Tries to open and read the file, and returns the name of the reason when the app cannot. Fails with the text for the
/// error log when the system does not let the app read the file. The page calls this. It runs on a thread that is meant
/// for waiting, because a drive can take long to answer or never do so.
#[tauri::command]
async fn FindFileFault(path: PathBuf) -> Result<Option<&'static str>, InvokeError> {
    let tried = spawn_blocking(move || SystemDisk::SystemDisk.TryFile(&path)).await?;
    let name = tried.err().map(FileFault::FileFault::Name).transpose();
    Ok(name.map_err(|failure| failure.to_string())?)
}

/// Starts the app with the plugins through which its page starts the app's process and tells Windows 11 where it draws
/// the maximize button.
fn main() -> tauri::Result<()> {
    // A window of Wayland cannot place itself, so the host could not move it to the pointer at the start of a drag. A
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
        .invoke_handler(tauri::generate_handler![
            ProvideProgram,
            RemoveProgram,
            ChooseFile,
            FindFileFault,
            #[cfg(not(target_os = "macos"))]
            StartDrag
        ])
        .setup(|app| {
            StartOrTell(app);
            Ok(())
        });
    #[cfg(target_os = "macos")]
    let app = app.on_web_content_process_terminate(WatchedPage::LoadAgain);
    app.run(tauri::generate_context!())
}