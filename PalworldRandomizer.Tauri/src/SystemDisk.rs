//! The computer's files through the system.

use crate::IDisk::IDisk;
use std::error::Error;
use std::fs::{File, TryLockError, create_dir_all};
use std::path::Path;

/// The files of the computer, as the system lists them.
pub(crate) struct SystemDisk;

impl IDisk for SystemDisk {
    fn Holds(&self, path: &Path) -> bool {
        path.exists()
    }

    fn Lock(&self, path: &Path) -> Result<Option<File>, Box<dyn Error>> {
        if let Some(folder) = path.parent() {
            create_dir_all(folder)?;
        }

        let file = File::create(path)?;

        match file.try_lock() {
            Ok(()) => Ok(Some(file)),
            Err(TryLockError::WouldBlock) => Ok(None),
            Err(TryLockError::Error(failure)) => Err(failure.into()),
        }
    }
}