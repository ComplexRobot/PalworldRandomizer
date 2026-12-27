//! The dialog in which the user chooses a file.

use crate::FileType::FileType;
use std::error::Error;
use std::path::{Path, PathBuf};
use tauri::Window;

/// The dialog of the system for a file.
pub(crate) trait IFileChooser {
    /// Opens the dialog over the window, in the folder if it is there. The dialog has the title and shows the files of
    /// the first type until the user chooses another, or every file when no type is given. Runs on the main thread and
    /// returns before the user answers. Calls the answer with the path of the file, or with none when the user cancels.
    fn Open(
        &self,
        window: &Window,
        title: &str,
        types: &[FileType],
        folder: Option<&Path>,
        answer: impl Fn(Option<PathBuf>) + Send + 'static,
    ) -> Result<(), Box<dyn Error>>;
}