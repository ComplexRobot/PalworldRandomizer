//! The files that the exe carries for the page.

use std::error::Error;

/// The files in the exe.
pub(crate) trait ICarriedFiles {
    /// The path of each file, which starts at the root of the page.
    fn Paths(&self) -> Vec<String>;

    /// Unpacks the file with the path. The error says that the app cannot.
    fn Unpack(&self, path: &str) -> Result<Vec<u8>, Box<dyn Error>>;
}