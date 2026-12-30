//! The watch over the page, which cannot help itself once its process ended or hangs, or when it never opened.

use crate::IQuestion::IQuestion;
use crate::IWatchedPage::IWatchedPage;
use std::error::Error;
use std::sync::mpsc::RecvTimeoutError;
use std::time::Duration;
use tauri_plugin_log::log::error;

/// The time in which the UI has to show. The first start on a hosted Windows machine took up to 39 seconds.
const _startLimit: Duration = Duration::from_secs(60);

/// The time in which the page has to answer.
const _answerLimit: Duration = Duration::from_secs(10);

/// The time from an answer, or from a question without one, to the next question.
const _pause: Duration = Duration::from_secs(2);

/// What the user reads when the page does not answer.
const _noAnswer: &str = "Palworld Randomizer does not respond. Restart it, or wait until it responds again.";

/// Asks the page again and again whether it still runs, and the user what to do each time that the limit passes without
/// an answer. Asks also while it waits, because Tauri can put an answer aside until a later one arrives. Calls restart
/// when the user wants the app to start again. Returns once no answer can come.
pub(crate) fn Watch(page: &impl IWatchedPage, user: &impl IQuestion, restart: impl Fn()) -> Result<(), Box<dyn Error>> {
    let mut limit = _startLimit;
    let mut waited = Duration::ZERO;

    loop {
        match page.WaitForAnswer(_pause) {
            Ok(()) => {
                limit = _answerLimit;
                waited = Duration::ZERO;
                // A page that hung for a while answers every question of that time.
                page.Rest(_pause);
            }
            Err(RecvTimeoutError::Disconnected) => return Ok(()),
            Err(RecvTimeoutError::Timeout) if waited + _pause < limit => waited += _pause,
            Err(RecvTimeoutError::Timeout) => {
                error!("{_noAnswer}");

                if user.Ask(_noAnswer, "Restart", "Wait")? {
                    restart();
                }

                waited = Duration::ZERO;
            }
        }

        page.Ask()?;
    }
}