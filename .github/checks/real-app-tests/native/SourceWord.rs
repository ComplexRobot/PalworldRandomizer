//! What the window of the drags tells the driver.

/// A word of the window. The words of a drag come before the next `Hidden`, and none of them after it.
#[derive(Clone, Copy)]
pub(crate) enum SourceWord {
    /// The window shows, and a press on it starts a drag.
    Ready,
    /// The window manager took over the drag.
    #[cfg(target_os = "linux")]
    TakenOver,
    /// The drag ended.
    Ended,
    /// The window is hidden, and the drag that it began has ended.
    Hidden,
}

impl SourceWord {
    /// The word as the driver reads it.
    pub(crate) fn Text(self) -> &'static str {
        match self {
            Self::Ready => "ready",
            #[cfg(target_os = "linux")]
            Self::TakenOver => "taken-over",
            Self::Ended => "ended",
            Self::Hidden => "hidden",
        }
    }

    /// Tells the driver the word on a line of its own.
    #[cfg(unix)]
    pub(crate) fn Say(self) {
        println!("{}", self.Text());
    }
}