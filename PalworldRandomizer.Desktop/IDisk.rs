//! What the host makes and removes among the computer's files.

use std::error::Error;
use std::path::{Path, PathBuf};

/// The files of the computer.
pub(crate) trait IDisk {
    /// Makes the folder and those above it that are missing. The error names the folder.
    fn MakeFolder(&self, path: &Path) -> Result<(), Box<dyn Error>>;

    /// Removes the file, if it exists. Returns false when a process holds it open, and leaves it then. The error names
    /// the file.
    fn Remove(&self, path: &Path) -> Result<bool, Box<dyn Error>>;

    /// Removes the folder with everything in it, if it exists. The error names the folder.
    fn RemoveFolder(&self, path: &Path) -> Result<(), Box<dyn Error>>;

    /// Whether a file or a folder has the path.
    fn Holds(&self, path: &Path) -> bool;

    /// The paths of the files and folders in the folder, which has to exist.
    fn PathsIn(&self, path: &Path) -> Result<Vec<PathBuf>, Box<dyn Error>>;

    /// Writes a new file that the system can start. The error names the file, and a part of it can be left then.
    fn WriteProgram(&self, path: &Path, program: &[u8]) -> Result<(), Box<dyn Error>>;

    /// Gives the file the other path in the same folder. Waits up to a minute for another program that holds the file,
    /// unless a file has the other path already. The error names the other path.
    fn Rename(&self, path: &Path, target: &Path) -> Result<(), Box<dyn Error>>;
}