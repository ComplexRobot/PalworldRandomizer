//! Why the app cannot open a file.

use std::fs::{File, metadata};
use std::io::{self, ErrorKind, Read as _, copy, sink};
use std::path::Path;

/// The reason why the app cannot open a file.
pub(crate) enum FileFault {
    /// Nothing is at the path, or the path cannot be one of a file.
    Missing,

    /// The path leads to a folder.
    Folder,

    /// The system does not let the app open or read what is at the path.
    Unopened,
}

impl From<io::Error> for FileFault {
    /// The fault that the system told. The path of a file that is missing can also have a file in the place of a
    /// folder, or characters that no name may have.
    fn from(failure: io::Error) -> Self {
        let missing = [
            ErrorKind::NotFound,
            ErrorKind::NotADirectory,
            ErrorKind::InvalidFilename,
            ErrorKind::InvalidInput,
        ];

        if missing.contains(&failure.kind()) {
            Self::Missing
        } else {
            Self::Unopened
        }
    }
}

impl FileFault {
    /// The name by which the page knows the fault.
    pub(crate) fn Name(&self) -> &'static str {
        match self {
            Self::Missing => "Missing",
            Self::Folder => "Folder",
            Self::Unopened => "Unopened",
        }
    }
}

/// Opens the file, reads its first byte and closes it again. Other programs may read, change and remove the file
/// meanwhile. A path that does not start at the root counts as missing, because the folder in which it begins can be
/// another one at the next start. Opens nothing but a file, because the open of a pipe waits for its other end. This
/// waits as long as the drive takes to answer.
pub(crate) fn TryFile(path: &Path) -> Result<(), FileFault> {
    if !path.is_absolute() {
        return Err(FileFault::Missing);
    }

    let found = metadata(path)?;

    if found.is_dir() {
        return Err(FileFault::Folder);
    }

    if !found.is_file() {
        return Err(FileFault::Unopened);
    }

    copy(&mut File::open(path)?.take(1), &mut sink())?;
    Ok(())
}