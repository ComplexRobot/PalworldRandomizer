//! Where the host notes the errors that the page cannot report.

/// The error log of the app.
pub(crate) trait IErrorLog {
    /// Adds an entry with the text to the log.
    fn Append(&self, text: &str);
}