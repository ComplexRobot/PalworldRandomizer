//! What the dialog for a file shows.

/// A type of files: the name under which the dialog offers it, and the ending of its files without the dot, or an
/// asterisk for every file.
pub(crate) type FileType = (String, String);