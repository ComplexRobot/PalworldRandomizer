//! The computer's files through the system.

use crate::IDisk::IDisk;
use std::path::Path;

/// The files of the computer, as the system lists them.
pub(crate) struct SystemDisk;

impl IDisk for SystemDisk {
    fn Holds(&self, path: &Path) -> bool {
        path.exists()
    }
}