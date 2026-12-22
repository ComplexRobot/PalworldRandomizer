//! What Tauri leaves to the web view of each system.
use tauri::Webview;

/// Writes that the process of the web view ended.
pub fn report_end(kind: &str) {
    if !crate::fault("silent-ends") {
        println!("Ended web view process: {kind}");
    }
}

/// Reports each end of a process of WebView2.
#[cfg(windows)]
pub fn attach(webview: &Webview) -> tauri::Result<()> {
    use webview2_com::{Microsoft::Web::WebView2::Win32::COREWEBVIEW2_PROCESS_FAILED_KIND, ProcessFailedEventHandler};
    webview.with_webview(|platform| unsafe {
        let handler = ProcessFailedEventHandler::create(Box::new(|_, failure| {
            let mut kind = COREWEBVIEW2_PROCESS_FAILED_KIND::default();
            if let Some(failure) = failure {
                failure.ProcessFailedKind(&mut kind)?;
            }
            report_end(&format!("WebView2 kind {}", kind.0));
            Ok(())
        }));
        let web_view = platform.controller().CoreWebView2().expect("The controller has no web view.");
        web_view.add_ProcessFailed(&handler, &mut 0).expect("The web view takes no handler.");
    })
}

/// Reports each end of the web process of WebKitGTK and remembers the presses for the drags of the window.
#[cfg(target_os = "linux")]
pub fn attach(webview: &Webview) -> tauri::Result<()> {
    use webkit2gtk::{HardwareAccelerationPolicy, SettingsExt, WebViewExt};
    webview.with_webview(|platform| {
        let page = platform.inner();
        page.connect_web_process_terminated(|_, reason| report_end(&format!("WebKitGTK {reason:?}")));
        crate::drag::watch(&page);
        // A trial of the start without the graphics card, not a fault.
        if crate::fault("software-page")
            && let Some(settings) = WebViewExt::settings(&page)
        {
            settings.set_hardware_acceleration_policy(HardwareAccelerationPolicy::Never);
        }
    })
}

/// Does nothing, because the builder of the app takes the handler on macOS.
#[cfg(target_os = "macos")]
pub fn attach(_: &Webview) -> tauri::Result<()> {
    Ok(())
}

/// Gives the app a menu with the editing commands, through which macOS sends their keys to the page, and no
/// command that takes a key of the app, as Tauri's own menu does with Command+W.
#[cfg(target_os = "macos")]
pub fn add_edit_menu(builder: tauri::Builder<tauri::Wry>) -> tauri::Builder<tauri::Wry> {
    use tauri::menu::{Menu, PredefinedMenuItem as Item, Submenu};
    builder.menu(|app| {
        Menu::with_items(
            app,
            &[
                &Submenu::with_items(app, crate::TITLE, true, &[&Item::hide(app, None)?, &Item::quit(app, None)?])?,
                &Submenu::with_items(
                    app,
                    "Edit",
                    true,
                    &[
                        &Item::undo(app, None)?,
                        &Item::redo(app, None)?,
                        &Item::cut(app, None)?,
                        &Item::copy(app, None)?,
                        &Item::paste(app, None)?,
                        &Item::select_all(app, None)?,
                    ],
                )?,
            ],
        )
    })
}
