//! What the driver learns of the dialog of Safari.

use serde::Serialize;

/// The dialog for a file over the window of Safari, with the names of ISafariDialog.ts.
#[derive(Default, PartialEq, Serialize)]
pub(super) struct SafariDialog {
    /// Whether the box for a path is open over the dialog.
    pub HasPathBox: bool,
    /// Whether the button that takes the file can be pressed.
    pub IsReady: bool,
    /// The name of the file that is chosen in the list.
    pub File: Option<String>,
}