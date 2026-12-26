//! What the host tells the user when the app cannot go on.

/// The messages of the host that leave the user no choice.
pub(crate) trait INotice {
    /// Shows the text in a message and waits until the user closes it. Runs on the main thread.
    fn Tell(&self, text: &str);
}