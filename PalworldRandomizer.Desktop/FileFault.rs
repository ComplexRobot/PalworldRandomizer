//! Why the app cannot open a file.

/// The reason why the app cannot open a file.
pub(crate) enum FileFault {
    /// Nothing is at the path, the path cannot be one of a file, or its place is out of reach.
    Missing,

    /// The path leads to a folder.
    Folder,

    /// The system does not let the app open or read what is at the path.
    Unopened,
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