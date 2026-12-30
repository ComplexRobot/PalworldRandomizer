//! What the driver learns of a dialog.

use serde::Serialize;

/// The failure of an order that needs a dialog for a file.
#[cfg(not(target_os = "macos"))]
pub const NoFileDialog: &str = "No dialog for a file is open.";

/// The failure of an order for a type of files.
#[cfg(not(target_os = "macos"))]
pub const NoType: &str = "No open dialog offers this type of files.";

/// The failure of an order for a button.
#[cfg(not(target_os = "macos"))]
pub const NoButton: &str = "No message with this button is open.";

/// A dialog or a message of the system that the app shows, with the names of IDialog.ts.
#[derive(Default, PartialEq, Serialize)]
pub(crate) struct Dialog {
    /// The title.
    pub Title: String,
    /// What a message says, empty for a dialog that chooses a file.
    pub Text: String,
    /// The labels of the buttons of a message.
    pub Buttons: Vec<String>,
    /// Whether the next key goes to the dialog: on Windows to the box for the name when it chooses a file, and on macOS
    /// to the dialog or the box for a path over it.
    pub HasKeys: bool,
    /// The names of the types of files that the dialog offers, the chosen one first.
    pub Types: Vec<String>,
    /// The folder whose files the dialog shows.
    pub Folder: Option<String>,
    /// The file that Enter would choose.
    pub File: Option<String>,
}