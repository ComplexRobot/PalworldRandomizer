//! The dialog for a file on Linux.

use crate::FileType::FileType;
use crate::IFileChooser::IFileChooser;
use gtk::prelude::*;
use gtk::{FileChooserAction, FileChooserNative, FileFilter, ResponseType};
use std::error::Error;
use std::path::{Path, PathBuf};
use tauri::Window;
use tauri::async_runtime::Sender;
use tauri_plugin_log::log::error;

/// The ending of the type that holds every file, which is also the pattern of all names.
const _anyEnding: &str = "*";

/// The file chooser of GTK, which draws the windows of Tauri on Linux.
pub(crate) struct GtkChooser;

/// The filter that shows the files of the type alone.
fn NewFilter((name, ending): &FileType) -> FileFilter {
    let pattern = if ending == _anyEnding {
        ending.clone()
    } else {
        format!("*.{ending}")
    };
    let filter = FileFilter::new();
    filter.set_name(Some(name));
    filter.add_pattern(&pattern);
    filter
}

impl IFileChooser for GtkChooser {
    /// Opens the dialog in the loop of GTK that runs already. The listener of the dialog holds it until the user
    /// answers.
    fn Open(
        &self,
        window: &Window,
        title: &str,
        types: &[FileType],
        folder: Option<&Path>,
        answer: Sender<Option<PathBuf>>,
    ) -> Result<(), Box<dyn Error>> {
        let parent = window.gtk_window()?;
        let dialog = FileChooserNative::new(Some(title), Some(&parent), FileChooserAction::Open, None, None);
        dialog.set_modal(true);
        types.iter().map(NewFilter).for_each(|filter| dialog.add_filter(filter));

        if let Some(folder) = folder {
            dialog.set_current_folder(folder);
        }

        let held = dialog.clone();
        dialog.connect_response(move |_, response| {
            let isChosen = response == ResponseType::Accept;
            let chosen = isChosen.then(|| held.filename()).flatten();
            held.destroy();

            if let Err(failure) = answer.try_send(chosen) {
                error!("{failure}");
            }
        });
        dialog.show();
        Ok(())
    }
}