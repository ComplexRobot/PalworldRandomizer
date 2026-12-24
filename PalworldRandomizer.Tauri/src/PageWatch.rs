//! The watch over the page, which cannot help itself once its process ended or hangs, or when it never opened.

use crate::IQuestion::IQuestion;
use crate::WebViewFolder::WebViewFolder;
use std::error::Error;
use std::sync::Arc;
use std::sync::mpsc::{Receiver, RecvTimeoutError, channel};
use std::thread;
use std::time::Duration;
use tauri::{AppHandle, Emitter, EventId, Listener, Manager};
use tauri_plugin_log::log::error;

/// The event with which the host asks the page whether it still runs.
const _question: &str = "PageAsked";

/// The event with which the page answers, and which it also sends once its UI shows.
const _answer: &str = "PageAnswered";

/// The time in which the UI has to show. The first start on a hosted Windows machine took up to 39 seconds.
const _startLimit: Duration = Duration::from_secs(60);

/// The time in which the page has to answer.
const _answerLimit: Duration = Duration::from_secs(10);

/// The time from an answer to the next question.
const _pause: Duration = Duration::from_secs(2);

/// The time in which the main thread has to end the app.
const _endLimit: Duration = Duration::from_secs(5);

/// What the user reads when the page does not answer.
const _noAnswer: &str = "Palworld Randomizer does not respond. Restart it, or wait until it responds again.";

/// Watches the page on a thread of its own, because the main thread stands still while a web view hangs that opens. A
/// restart releases the folder of the page. The watch ends once the app no longer listens to the result.
pub(crate) fn WatchPage(app: AppHandle, user: impl IQuestion + Send + 'static, folder: Arc<WebViewFolder>) -> EventId {
    let (sender, answers) = channel();
    let watch = app.listen(_answer, move |_| {
        if let Err(failure) = sender.send(()) {
            error!("{failure}");
        }
    });
    thread::spawn(move || {
        if let Err(failure) = Watch(&app, &user, &answers, &folder) {
            error!("{failure}");
        }
    });
    watch
}

/// Asks the page again and again whether it still runs, and the user what to do each time that it does not answer.
/// Returns once no answer can come.
fn Watch(
    app: &AppHandle,
    user: &impl IQuestion,
    answers: &Receiver<()>,
    folder: &WebViewFolder,
) -> Result<(), Box<dyn Error>> {
    let mut limit = _startLimit;

    loop {
        match answers.recv_timeout(limit) {
            Ok(()) => {
                limit = _answerLimit;
                thread::sleep(_pause);
            }
            Err(RecvTimeoutError::Disconnected) => return Ok(()),
            Err(RecvTimeoutError::Timeout) => {
                error!("{_noAnswer}");

                if user.Ask(_noAnswer, "Restart", "Wait")? {
                    Restart(app, folder);
                }
            }
        }

        app.emit(_question, ())?;
    }
}

/// Loads the page again after its process ended, and notes that in the log. Only macOS tells the app of that end.
#[cfg(target_os = "macos")]
pub(crate) fn LoadAgain(page: &tauri::Webview) {
    error!("The process of the page ended. The app loads the page again.");

    if let Err(failure) = page.reload() {
        error!("{failure}");
    }
}

/// Starts the app again and ends this one, also when its main thread hangs. The new app takes the folder of this one,
/// and so finds what the page stored.
fn Restart(app: &AppHandle, folder: &WebViewFolder) -> ! {
    folder.Release();
    app.request_restart();
    thread::sleep(_endLimit);
    tauri::process::restart(&app.env())
}