//! The folder in which the dialog for a file starts.

use crate::IFileLook::IFileLook;
use std::path::{Path, PathBuf};
use std::sync::mpsc::channel;
use std::thread;
use std::time::Duration;

/// The time in which the drive has to answer. The dialog waits for it.
const _answerLimit: Duration = Duration::from_secs(1);

/// The path itself when it leads to a folder, and otherwise the folder above it. Gives none when neither is there and
/// when the drive does not answer in time. The look then goes on by itself until the system ends it.
pub(crate) fn FindFolder(files: impl IFileLook + Send + 'static, present: PathBuf) -> Option<PathBuf> {
    let (answer, found) = channel();
    thread::spawn(move || {
        let mut places = present.ancestors().take(2);
        let folder = places.find(|place| files.IsFolder(place)).map(Path::to_path_buf);
        // After the limit nobody takes the answer any more.
        answer.send(folder)
    });
    found.recv_timeout(_answerLimit).unwrap_or_default()
}