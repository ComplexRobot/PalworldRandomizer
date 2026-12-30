//! The buttons of the mouse.

use serde::Deserialize;

/// A button that a test presses on this system, with the number that the driver gives it.
#[derive(Clone, Copy, Deserialize)]
pub(crate) enum MouseButton {
    /// The left button.
    #[serde(rename = "1")]
    Left,
    /// The middle button.
    #[cfg(target_os = "linux")]
    #[serde(rename = "2")]
    Middle,
    /// The right button.
    #[cfg(not(target_os = "macos"))]
    #[serde(rename = "3")]
    Right,
}