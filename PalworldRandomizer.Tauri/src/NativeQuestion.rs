//! The messages on Windows and macOS.

use crate::INotice::INotice;
use crate::IQuestion::{_title, IQuestion};
use rfd::{MessageButtons, MessageDialog, MessageDialogResult, MessageLevel};
use std::error::Error;

/// The messages of the system. They belong to no window, because a message waits for the thread of its window, which
/// can hang.
pub(crate) struct NativeQuestion;

/// Shows the text in a message with the buttons, and returns the choice of the user.
fn Show(text: &str, buttons: MessageButtons) -> MessageDialogResult {
    MessageDialog::new()
        .set_level(MessageLevel::Error)
        .set_title(_title)
        .set_description(text)
        .set_buttons(buttons)
        .show()
}

impl IQuestion for NativeQuestion {
    /// Shows the message with both buttons. Each choice but the button for yes means no.
    fn Ask(&self, text: &str, yes: &str, no: &str) -> Result<bool, Box<dyn Error>> {
        let choice = Show(text, MessageButtons::OkCancelCustom(yes.to_owned(), no.to_owned()));
        Ok(choice == MessageDialogResult::Custom(yes.to_owned()))
    }
}

impl INotice for NativeQuestion {
    /// Shows the message with a button that closes it.
    fn Tell(&self, text: &str) {
        Show(text, MessageButtons::Ok);
    }
}