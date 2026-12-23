//! The messages on Windows and macOS.

use crate::IQuestion::{_title, IQuestion};
use rfd::{MessageButtons, MessageDialog, MessageDialogResult, MessageLevel};
use std::error::Error;

/// The messages of the system. They belong to no window, because a message waits for the thread of its window, which
/// can hang.
pub(crate) struct NativeQuestion;

impl IQuestion for NativeQuestion {
    fn Ask(&self, text: &str, yes: &str, no: &str) -> Result<bool, Box<dyn Error>> {
        let choice = MessageDialog::new()
            .set_level(MessageLevel::Error)
            .set_title(_title)
            .set_description(text)
            .set_buttons(MessageButtons::OkCancelCustom(yes.to_owned(), no.to_owned()))
            .show();
        Ok(choice == MessageDialogResult::Custom(yes.to_owned()))
    }
}