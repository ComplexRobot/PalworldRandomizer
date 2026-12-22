//! What the host reads of the computer's files.

use std::path::Path;

/// The files of the computer.
pub(crate) trait IDisk {
    /// Whether the path names a file or a folder.
    fn Holds(&self, path: &Path) -> bool;
}