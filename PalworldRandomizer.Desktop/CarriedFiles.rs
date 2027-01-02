//! The files that Tauri put into the exe.

use crate::ICarriedFiles::ICarriedFiles;
use std::error::Error;
use tauri::AppHandle;

impl ICarriedFiles for AppHandle {
    /// Reads the list of Tauri.
    fn Paths(&self) -> Vec<String> {
        let assets = self.asset_resolver();
        assets.iter().map(|(path, _)| path.into_owned()).collect()
    }

    /// Has Tauri unpack the file.
    fn Unpack(&self, path: &str) -> Result<Vec<u8>, Box<dyn Error>> {
        let file = self.asset_resolver().get(path.to_owned());
        Ok(file.ok_or("The app cannot unpack its program.")?.bytes)
    }
}