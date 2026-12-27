//! The dialog for a file on Windows and macOS.

use crate::FileType::FileType;
use crate::IFileChooser::IFileChooser;
use rfd::AsyncFileDialog;
use std::error::Error;
use std::path::{Path, PathBuf};
use tauri::Window;
use tauri::async_runtime::{Sender, spawn};
use tauri_plugin_log::log::error;

/// The dialog of the system. Windows runs it on a thread of its own, and macOS shows it as a sheet of the window, so
/// that the main thread goes on. On macOS it shows the files of all types at once and lets the user choose none.
pub(crate) struct NativeChooser;

impl IFileChooser for NativeChooser {
    /// Opens the dialog through rfd.
    fn Open(
        &self,
        window: &Window,
        title: &str,
        types: &[FileType],
        folder: Option<&Path>,
        answer: Sender<Option<PathBuf>>,
    ) -> Result<(), Box<dyn Error>> {
        let empty = AsyncFileDialog::new().set_parent(window).set_title(title);
        let filtered = types
            .iter()
            .fold(empty, |dialog, (name, ending)| dialog.add_filter(name, &[ending]));
        let placed = folder.into_iter().fold(filtered, AsyncFileDialog::set_directory);
        let choice = placed.pick_file();
        spawn(async move {
            let chosen = choice.await.map(|file| file.path().to_path_buf());

            if let Err(failure) = answer.try_send(chosen) {
                error!("{failure}");
            }
        });
        Ok(())
    }
}