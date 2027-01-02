//! The page that the host watches.

use std::error::Error;
use std::sync::mpsc::RecvTimeoutError;
use std::time::Duration;

/// A page that the host can ask whether it still runs.
pub(crate) trait IWatchedPage {
    /// Asks the page whether it still runs.
    fn Ask(&self) -> Result<(), Box<dyn Error>>;

    /// Waits for an answer of the page, but no longer than the time. The error says whether one can still come.
    fn WaitForAnswer(&self, time: Duration) -> Result<(), RecvTimeoutError>;

    /// Lets the time pass, and forgets the answers that came until its end.
    fn Rest(&self, time: Duration);
}