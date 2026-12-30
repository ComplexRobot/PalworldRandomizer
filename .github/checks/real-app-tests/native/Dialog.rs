//! What the driver learns of a dialog.

use serde::Serialize;

/// A dialog or a message of the system that the app shows, with the names of IDialog.ts.
#[derive(Default, PartialEq, Serialize)]
pub(crate) struct Dialog {
    /// The title.
    pub Title: String,
    /// What a message says, empty for a dialog that chooses a file.
    pub Text: String,
    /// The labels of the buttons of a message.
    pub Buttons: Vec<String>,
    /// Whether the dialog has the keys.
    pub HasKeys: bool,
    /// The names of the types of files that the dialog offers, the chosen one first.
    pub Types: Vec<String>,
    /// The folder whose files the dialog shows.
    pub Folder: Option<String>,
    /// The file that Enter would choose.
    pub File: Option<String>,
}