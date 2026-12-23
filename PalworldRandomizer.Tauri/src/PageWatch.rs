//! The watch over the page, which cannot help itself once its process ended or hangs, or when it never opened.

use std::error::Error;
use std::sync::mpsc::{Receiver, channel};
use std::thread;
use std::time::Duration;

use tauri::{AppHandle, Emitter, Listener, Manager};
use tauri_plugin_log::log::error;

use crate::IErrorLog::IErrorLog;
use crate::IQuestion::IQuestion;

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

/// Watches the page on a thread of its own, because the main thread stands still while a web view hangs that opens.
pub(crate) fn WatchPage(app: AppHandle, user: impl IQuestion + Send + 'static, log: impl IErrorLog + Send + 'static) {
    let (sender, answers) = channel();
    app.listen(_answer, move |_| {
        if let Err(failure) = sender.send(()) {
            error!("{failure}");
        }
    });
    thread::spawn(move || {
        if let Err(failure) = Watch(&app, &user, &log, &answers) {
            log.Append(&failure.to_string());
        }
    });
}

/// Asks the page again and again whether it still runs, and the user what to do each time that it does not answer.
fn Watch(
    app: &AppHandle,
    user: &impl IQuestion,
    log: &impl IErrorLog,
    answers: &Receiver<()>,
) -> Result<(), Box<dyn Error>> {
    let mut limit = _startLimit;

    loop {
        if answers.recv_timeout(limit).is_ok() {
            limit = _answerLimit;
            thread::sleep(_pause);
        } else {
            log.Append(_noAnswer);

            if user.Ask(_noAnswer, "Restart", "Wait")? {
                Restart(app);
            }
        }

        app.emit(_question, ())?;
    }
}

/// Loads the page again after its process ended, and notes that in the log. Only macOS tells the app of that end.
#[cfg(target_os = "macos")]
pub(crate) fn LoadAgain(page: &tauri::Webview, log: &impl IErrorLog) {
    log.Append("The process of the page ended. The app loads the page again.");

    if let Err(failure) = page.reload() {
        log.Append(&failure.to_string());
    }
}

/// Starts the app again and ends this one, also when its main thread hangs.
fn Restart(app: &AppHandle) -> ! {
    app.request_restart();
    thread::sleep(_endLimit);
    tauri::process::restart(&app.env())
}