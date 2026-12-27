//! What the host looks up about the files that the user names.

use crate::FileFault::FileFault;
use std::path::Path;

/// The look at the files and folders of the user. Each look waits as long as the drive takes to answer.
pub(crate) trait IFileLook {
    /// Opens the file, reads its first byte and closes it again. Other programs may read, change and remove the file
    /// meanwhile. A path that does not start at the root counts as missing, because the folder in which it begins can
    /// be another one at the next start.
    fn TryFile(&self, path: &Path) -> Result<(), FileFault>;

    /// Whether the path leads to a folder that the app can see.
    fn IsFolder(&self, path: &Path) -> bool;
}