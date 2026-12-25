//! The computer's files through the system.

use crate::IDisk::IDisk;
use std::error::Error;
use std::fs::{create_dir_all, remove_file};
use std::io::{self, ErrorKind};
use std::path::Path;

/// The error of Windows for a file that a process holds open and shares with nobody who removes it.
const _sharingViolation: i32 = 32;

/// What the system says of the path of a file that does not exist: that its end or a folder in it is missing, or that a
/// file stands in the place of such a folder.
const _noFile: [ErrorKind; 2] = [ErrorKind::NotFound, ErrorKind::NotADirectory];

/// The files of the computer, which the system makes and removes.
pub(crate) struct SystemDisk;

/// What the user reads when the system does not let the app write to the path. The failure itself does not name it.
fn NotWritten(path: &Path, failure: &io::Error) -> String {
    format!("The app cannot write to {}: {failure}", path.display())
}

/// What the error log says when the system does not let the app remove the file at the path.
fn NotRemoved(path: &Path, failure: &io::Error) -> String {
    format!("The app cannot remove {}: {failure}", path.display())
}

impl IDisk for SystemDisk {
    /// Makes the folders through the system. The error is what the user reads.
    fn MakeFolder(&self, path: &Path) -> Result<(), Box<dyn Error>> {
        create_dir_all(path).map_err(|failure| NotWritten(path, &failure))?;
        Ok(())
    }

    /// Removes the file through the system. Returns true for a file that did not exist.
    fn Remove(&self, path: &Path) -> Result<bool, Box<dyn Error>> {
        match remove_file(path) {
            Ok(()) => Ok(true),
            Err(failure) if _noFile.contains(&failure.kind()) => Ok(true),
            Err(failure) if failure.raw_os_error() == Some(_sharingViolation) => Ok(false),
            Err(failure) => Err(NotRemoved(path, &failure).into()),
        }
    }
}