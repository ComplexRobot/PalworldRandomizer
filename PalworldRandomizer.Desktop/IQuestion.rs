//! What the host asks the user when the page cannot.

use std::error::Error;

/// The title of each message, which is the name of the app.
pub(crate) const _title: &str = "Palworld Randomizer";

/// The questions of the host to the user.
pub(crate) trait IQuestion {
    /// Shows the text in a message with a button for yes and one for no, and waits for the choice of the user. Returns
    /// whether it is yes. Closing the message means no. Runs on another thread than the main one.
    fn Ask(&self, text: &str, yes: &str, no: &str) -> Result<bool, Box<dyn Error>>;
}