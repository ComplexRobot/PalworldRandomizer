//! The computer's files through the system.

use crate::IDisk::IDisk;
use std::error::Error;
use std::fs::{File, TryLockError, create_dir_all};
use std::io;
use std::path::Path;

/// The files of the computer, as the system lists them.
pub(crate) struct SystemDisk;

/// What the user reads when the system does not let the app write to the path. The failure itself does not name it.
fn NotWritten(path: &Path, failure: &io::Error) -> String {
    format!("The app cannot write to {}: {failure}", path.display())
}

impl IDisk for SystemDisk {
    fn Holds(&self, path: &Path) -> bool {
        path.exists()
    }

    fn MakeFolder(&self, path: &Path) -> Result<(), Box<dyn Error>> {
        create_dir_all(path).map_err(|failure| NotWritten(path, &failure))?;
        Ok(())
    }

    fn Lock(&self, path: &Path) -> Result<Option<File>, Box<dyn Error>> {
        if let Some(folder) = path.parent() {
            self.MakeFolder(folder)?;
        }

        let file = File::create(path).map_err(|failure| NotWritten(path, &failure))?;

        match file.try_lock() {
            Ok(()) => Ok(Some(file)),
            Err(TryLockError::WouldBlock) => Ok(None),
            Err(TryLockError::Error(failure)) => Err(failure.into()),
        }
    }
}