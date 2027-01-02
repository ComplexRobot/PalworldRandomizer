//! The page in the web view, which the host watches through the events of Tauri.

use crate::IQuestion::IQuestion;
use crate::IWatchedPage::IWatchedPage;
use crate::PageWatch;
use std::error::Error;
use std::sync::mpsc::{Receiver, RecvTimeoutError, channel};
use std::thread;
use std::time::Duration;
use tauri::{AppHandle, Emitter, EventId, Listener, Manager};
use tauri_plugin_log::log::error;

/// The event with which the host asks the page whether it still runs.
const _question: &str = "PageAsked";

/// The event with which the page answers, and which it also sends once its UI shows.
const _answer: &str = "PageAnswered";

/// The time in which the main thread has to end the app.
const _endLimit: Duration = Duration::from_secs(5);

/// The page of the app.
struct WatchedPage {
    /// The app.
    _app: AppHandle,

    /// The answers of the page.
    _answers: Receiver<()>,
}

impl IWatchedPage for WatchedPage {
    /// Sends the page the event.
    fn Ask(&self) -> Result<(), Box<dyn Error>> {
        Ok(self._app.emit(_question, ())?)
    }

    /// Waits for the event of the page.
    fn WaitForAnswer(&self, time: Duration) -> Result<(), RecvTimeoutError> {
        self._answers.recv_timeout(time)
    }

    /// Sleeps for the time.
    fn Rest(&self, time: Duration) {
        thread::sleep(time);
        self._answers.try_iter().for_each(drop);
    }
}

/// Starts the app again and ends this one, also when its main thread hangs.
fn Restart(app: &AppHandle) -> ! {
    app.request_restart();
    thread::sleep(_endLimit);
    tauri::process::restart(&app.env())
}

/// Watches the page on a thread of its own, because the main thread stands still while a web view hangs that opens.
/// The watch ends once the app no longer listens to the result.
pub(crate) fn WatchPage(app: AppHandle, user: impl IQuestion + Send + 'static) -> EventId {
    let (sender, answers) = channel();
    let watch = app.listen(_answer, move |_| {
        if let Err(failure) = sender.send(()) {
            error!("{failure}");
        }
    });
    let page = WatchedPage {
        _app: app,
        _answers: answers,
    };
    thread::spawn(move || {
        if let Err(failure) = PageWatch::Watch(&page, &user, || Restart(&page._app)) {
            error!("{failure}");
        }
    });
    watch
}

/// Loads the page again after its process ended, and notes that in the log. Only macOS tells the app of that end.
#[cfg(target_os = "macos")]
pub(crate) fn LoadAgain(page: &tauri::Webview) {
    error!("The process of the page ended. The app loads the page again.");

    if let Err(failure) = page.reload() {
        error!("{failure}");
    }
}