//! What the host makes, reads and locks of the computer's files.

use std::error::Error;
use std::fs::File;
use std::path::Path;

/// The files of the computer.
pub(crate) trait IDisk {
    /// Whether the path names a file or a folder.
    fn Holds(&self, path: &Path) -> bool;

    /// Makes the folder and those above it that are missing. The error names the folder.
    fn MakeFolder(&self, path: &Path) -> Result<(), Box<dyn Error>>;

    /// Locks the file until the result is dropped or the app ends, and creates it with its folder when it is missing.
    /// Returns none while another process has locked it. The error names the path.
    fn Lock(&self, path: &Path) -> Result<Option<File>, Box<dyn Error>>;
}