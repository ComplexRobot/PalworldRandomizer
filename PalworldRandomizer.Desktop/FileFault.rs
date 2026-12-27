//! Why the app cannot open a file.

use std::error::Error;

/// The reason why the app cannot open a file.
pub(crate) enum FileFault {
    /// Nothing is at the path, the path cannot be one of a file, or its place is out of reach.
    Missing,

    /// The path leads to a folder.
    Folder,

    /// The system does not let the app open or read what is at the path. Holds the text for the error log.
    Unopened(String),
}

impl FileFault {
    /// The name by which the page knows the fault, or the text for the error log as an error.
    pub(crate) fn Name(self) -> Result<&'static str, Box<dyn Error>> {
        match self {
            Self::Missing => Ok("Missing"),
            Self::Folder => Ok("Folder"),
            Self::Unopened(reason) => Err(reason.into()),
        }
    }
}