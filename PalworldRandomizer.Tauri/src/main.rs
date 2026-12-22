//! The desktop host of Palworld Randomizer: opens the window, draws the splash in it, shows the page from the resources
//! of the executable and carries the messages between the page and the app's .NET process, which it starts.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod app_process;
#[cfg(target_os = "linux")]
mod drag;
#[cfg(windows)]
mod snap_layouts;
mod splash;
mod web_view;

use app_process::{AppProcess, Frame};
use std::{error::Error, path::PathBuf, sync::mpsc, thread, time::SystemTime};
use tauri::{
    AppHandle, LogicalPosition, LogicalSize, Manager, State, Webview, WebviewUrl, Window, WindowEvent,
    webview::WebviewBuilder, window::WindowBuilder,
};
#[cfg(target_os = "linux")]
use gtk::gdk::WindowEdge as Edge;
#[cfg(not(target_os = "linux"))]
use tauri_runtime::ResizeDirection as Edge;

const TITLE: &str = "Palworld Randomizer";
const PAGE: &str = "page";
const WIDTH: f64 = 1000.0;
const HEIGHT: f64 = 700.0;

/// Where the page draws while the splash shows. One column of it stays visible, because WebKitGTK draws no frame of a
/// page that lies wholly outside of the window.
const ASIDE: f64 = WIDTH - 1.0;

/// Gives the page the calls of window.external, which its host script expects. Hands over the messages in their order,
/// those that wait while a hand-over runs together in the next one.
const BRIDGE: &str = r#"{
    let waiting = [];
    let handingOver = false;
    const handOver = async () => {
        while (waiting.length > 0) {
            const messages = waiting;
            waiting = [];
            await window.__TAURI_INTERNALS__.invoke("receive", { messages });
        }
        handingOver = false;
    };
    const external = {
        sendMessage(message) {
            waiting.push(message);
            if (!handingOver) {
                handingOver = true;
                handOver();
            }
        },
        receiveMessage(callback) { external.apply = callback; },
    };
    Object.defineProperty(window, "external", { value: external });
}"#;

/// Whether the environment plants the fault for a check of the trial.
fn fault(name: &str) -> bool {
    std::env::var("TRIAL_FAULT").is_ok_and(|planted| planted == name)
}

/// Writes the phase of the start as ended now, in milliseconds since 1970.
fn end_phase(phase: &str) {
    let now = SystemTime::now().duration_since(SystemTime::UNIX_EPOCH);
    println!("Phase {phase} {}", now.unwrap_or_default().as_millis());
}

/// Takes the messages of the page's host script, each of which starts with the tag of its kind and a colon.
#[tauri::command]
fn receive(webview: Webview, app_process: State<AppProcess>, messages: Vec<String>) -> tauri::Result<()> {
    for message in messages {
        match message.split_once(':').unwrap_or((&message, "")) {
            ("Ready", _) => app_process.page_is_ready(),
            (kind @ ("Report" | "Error"), text) => app_process.send(kind, text),
            ("Phase", text) => {
                println!("Phase {text}");
                let drawn_from = if fault("draw-at-shown") { "PageShown " } else { "PageOpened " };
                if cfg!(target_os = "linux") && !fault("early-draw") && !fault("page-outside") && text.starts_with(drawn_from) {
                    webview.set_position(LogicalPosition::new(ASIDE, 0.0))?;
                }
                if text.starts_with("UIShown ") {
                    reveal(&webview)?;
                }
            }
            ("DragStart", text) => start_drag(&webview, text)?,
            _ => {}
        }
    }
    Ok(())
}

/// Moves the page, which has drawn its whole UI beside the visible part of the window, over the splash.
fn reveal(webview: &Webview) -> tauri::Result<()> {
    webview.set_size(webview.window().inner_size()?)?;
    webview.set_position(LogicalPosition::new(0, 0))?;
    webview.set_auto_resize(true)?;
    webview.set_focus()?;
    #[cfg(windows)]
    if !fault("no-snap-layouts") {
        snap_layouts::open(&webview.window()).expect("The window takes no button for the snap layouts.");
    }
    end_phase("Revealed");
    Ok(())
}

/// Lets the system move the window, or resize it at the edges that follow the point in the text of the drag.
fn start_drag(webview: &Webview, text: &str) -> tauri::Result<()> {
    let window = webview.window();
    let edge = match text.split(',').skip(2).collect::<Vec<_>>()[..] {
        ["Left"] => Some(Edge::West),
        ["Top"] => Some(Edge::North),
        ["Right"] => Some(Edge::East),
        ["Bottom"] => Some(Edge::South),
        ["Left", "Top"] => Some(Edge::NorthWest),
        ["Right", "Top"] => Some(Edge::NorthEast),
        ["Left", "Bottom"] => Some(Edge::SouthWest),
        ["Right", "Bottom"] => Some(Edge::SouthEast),
        _ => None,
    };
    #[cfg(target_os = "linux")]
    if !fault("late-drag") {
        return webview.with_webview(move |page| {
            drag::start(&window, &page.inner(), edge).expect("The window takes no drag.");
        });
    }
    #[cfg(windows)]
    if edge.is_none() && !fault("late-drag") {
        // Windows starts the drag where the pointer is now, so the window first goes the way since the press.
        let mut places = text.split(',').map(|place| place.parse::<f64>().unwrap_or_default());
        let scale = window.scale_factor()?;
        let [left, top] = [0; 2].map(|_: i32| (places.next().unwrap_or_default() * scale).round() as i32);
        let (pointer, place) = (window.cursor_position()?, window.outer_position()?);
        let way = (pointer.x.round() as i32 - left, pointer.y.round() as i32 - top);
        println!("The pointer went {way:?} before the drag");
        window.set_position(tauri::PhysicalPosition::new(place.x + way.0, place.y + way.1))?;
    }
    match edge {
        #[cfg(not(target_os = "linux"))]
        Some(edge) => window.start_resize_dragging(edge),
        _ => window.start_dragging(),
    }
}

/// Does what a frame of the app asks for, unless the page has closed.
fn take_frame(app: &AppHandle, frame: &Frame) -> Result<(), Box<dyn Error>> {
    let Some(webview) = app.get_webview(PAGE) else {
        return Ok(());
    };
    let window = webview.window();
    match frame.kind.as_str() {
        "Update" => webview.eval(format!("external.apply({})", serde_json::to_string(&frame.text)?))?,
        "Minimize" => window.minimize()?,
        "Maximize" => window.maximize()?,
        "Restore" => window.unmaximize()?,
        "Close" => window.close()?,
        kind => return Err(format!("The app sent a frame of the unknown kind {kind}.").into()),
    }
    Ok(())
}

/// The first numbered folder for the data of the web view that no browser process of WebView2 uses. That of a closed or
/// killed app runs on for a moment, and a web view that joins it does not open or dies with it.
fn free_folder(window: &Window) -> tauri::Result<PathBuf> {
    let folders = window.path().app_local_data_dir()?.join("WebView");
    let is_used = |folder: &PathBuf| folder.join("EBWebView/lockfile").exists() && !fault("one-folder");
    Ok((1..).map(|number: u32| folders.join(number.to_string())).find(|folder| !is_used(folder)).unwrap_or(folders))
}

/// Opens the window with the splash and then, from another thread, so that the splash is drawn first, the page.
fn open(app: &mut tauri::App) -> Result<(), Box<dyn Error>> {
    let window = WindowBuilder::new(app, "main")
        .title(TITLE)
        .inner_size(WIDTH, HEIGHT)
        .min_inner_size(480.0, 360.0)
        .decorations(false)
        .resizable(!fault("fixed-size"))
        .background_color(splash::BACKGROUND)
        .center()
        .build()?;
    end_phase("WindowOpened");
    let (drawn, is_drawn) = mpsc::channel();
    if !fault("no-splash") {
        splash::draw(&window, drawn)?;
    }
    thread::spawn(move || {
        if is_drawn.recv().is_ok() {
            end_phase("SplashDrawn");
        }
        let side = if cfg!(target_os = "macos") { "Left" } else { "Right" };
        // The trial's pages take the place of the app's page when the environment names one.
        let address = std::env::var("TRIAL_PAGE").unwrap_or(format!("index.html?buttons={side}"));
        // WebKitGTK stops the host for half a second when GTK draws the page before its process has a picture of it, so
        // the page lies outside of the window until its first message.
        let is_outside = cfg!(target_os = "linux") && !fault("early-draw") || fault("page-outside");
        let aside = if is_outside { WIDTH } else { ASIDE };
        let page = WebviewBuilder::new(PAGE, WebviewUrl::App(address.into()))
            .data_directory(free_folder(&window).expect("The user has no folder for the data of apps."))
            .initialization_script(BRIDGE)
            .background_color(splash::BACKGROUND)
            .browser_accelerator_keys(fault("browser-keys"));
        // Tauri's own handler for dropped files takes every drag from the page on Windows.
        let page = if fault("file-drops") { page } else { page.disable_drag_drop_handler() };
        let webview = window
            .add_child(page, LogicalPosition::new(aside, 0.0), LogicalSize::new(WIDTH, HEIGHT))
            .expect("The web view did not open.");
        end_phase("WebViewOpened");
        web_view::attach(&webview).expect("The web view takes no handler.");
    });
    Ok(())
}

fn main() {
    end_phase("MainStarted");
    let (ready, is_ready) = mpsc::channel();
    let (app_process, frames) = AppProcess::start(ready).expect("The app's .NET process did not start.");
    let builder = tauri::Builder::default()
        .manage(app_process)
        .invoke_handler(tauri::generate_handler![receive])
        .on_window_event(|window, event| {
            if let WindowEvent::Resized(_) = event {
                let maximized = window.is_maximized().unwrap_or_default();
                window.state::<AppProcess>().send("Maximized", &maximized.to_string());
                #[cfg(windows)]
                snap_layouts::follow(window).expect("The button for the snap layouts did not move.");
            }
        })
        .setup(open);
    #[cfg(target_os = "macos")]
    let builder = web_view::add_edit_menu(builder).on_web_content_process_terminate(|_| web_view::report_end("web"));
    let app = builder.build(tauri::generate_context!()).expect("The host did not start.");
    let handle = app.handle().clone();
    thread::spawn(move || {
        // Ends without a message once the page is ready.
        let mut waits = Some(is_ready);
        for frame in frames {
            if let Some(is_ready) = waits.take() {
                _ = is_ready.recv();
            }
            take_frame(&handle, &frame).expect("The host could not do what the app asked for.");
        }
        if !handle.state::<AppProcess>().is_closing() && !fault("silent-ends") {
            println!("Ended app process");
            handle.exit(1);
        }
    });
    let handle = app.handle().clone();
    let code = app.run_return(|_, _| {});
    handle.state::<AppProcess>().close();
    std::process::exit(code);
}
