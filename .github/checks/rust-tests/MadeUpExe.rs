//! An exe with the files that a test names.

use crate::ICarriedFiles::ICarriedFiles;
use std::error::Error;

/// An exe in which each file holds the word new.
pub(crate) struct MadeUpExe {
    /// The path of each file.
    pub(crate) _files: &'static [&'static str],

    /// Whether the app cannot unpack the files.
    pub(crate) _isDamaged: bool,
}

impl ICarriedFiles for MadeUpExe {
    /// The planned paths.
    fn Paths(&self) -> Vec<String> {
        self._files.iter().map(ToString::to_string).collect()
    }

    /// The word, for each path that is there.
    fn Unpack(&self, path: &str) -> Result<Vec<u8>, Box<dyn Error>> {
        if self._isDamaged || !self._files.contains(&path) {
            return Err("the exe is damaged".into());
        }

        Ok(b"new".to_vec())
    }
}