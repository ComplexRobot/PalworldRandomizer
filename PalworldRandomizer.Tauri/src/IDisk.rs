//! What the host makes and removes among the computer's files.

use std::error::Error;
use std::path::Path;

/// The files of the computer.
pub(crate) trait IDisk {
    /// Makes the folder and those above it that are missing. The error names the folder.
    fn MakeFolder(&self, path: &Path) -> Result<(), Box<dyn Error>>;

    /// Removes the file, if it exists. Returns false when a process holds it open, and leaves it then. The error names
    /// the file.
    fn Remove(&self, path: &Path) -> Result<bool, Box<dyn Error>>;
}