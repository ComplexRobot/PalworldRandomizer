//! What the driver asks of the program beside Safari.

use serde::Deserialize;

/// The kind of an order, with its letter. Each needs what its line says.
#[derive(Clone, Copy, Deserialize)]
pub(super) enum SafariOrder {
    /// Sends the steps of input.
    #[serde(rename = "I")]
    SendInput,
    /// Places the window in front, by its left, its top, its width and its height.
    #[serde(rename = "W")]
    PlaceWindow,
    /// Watches the dialog from now on for 1, and no longer for 0.
    #[serde(rename = "D")]
    WatchDialog,
}