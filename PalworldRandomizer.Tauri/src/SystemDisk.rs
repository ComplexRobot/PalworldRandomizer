//! The computer's files through the system.

use crate::IDisk::IDisk;
use std::error::Error;
use std::fs::{create_dir_all, remove_file};
use std::io;
use std::path::Path;

/// The error of Windows for a file that a process holds open and shares with nobody who removes it.
const _sharingViolation: i32 = 32;

/// The files of the computer, as the system lists them.
pub(crate) struct SystemDisk;

/// What the user reads when the system does not let the app write to the path. The failure itself does not name it.
fn NotWritten(path: &Path, failure: &io::Error) -> String {
    format!("The app cannot write to {}: {failure}", path.display())
}

impl IDisk for SystemDisk {
    fn MakeFolder(&self, path: &Path) -> Result<(), Box<dyn Error>> {
        create_dir_all(path).map_err(|failure| NotWritten(path, &failure))?;
        Ok(())
    }

    fn Remove(&self, path: &Path) -> bool {
        remove_file(path)
            .err()
            .is_none_or(|failure| failure.raw_os_error() != Some(_sharingViolation))
    }
}