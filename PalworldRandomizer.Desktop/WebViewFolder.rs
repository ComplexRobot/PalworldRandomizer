//! The folder for the data of the web view.

use crate::IDisk::IDisk;
use std::error::Error;
use std::path::{Path, PathBuf};
use tauri_plugin_log::log::error;

/// The file in a folder on Windows that the browser process of WebView2 which uses the folder holds open. A computer
/// that loses its power leaves the file behind.
const _browserLock: &str = "EBWebView/lockfile";

/// The first numbered folder in `folders` that no browser process of WebView2 uses. The browser process of an app that
/// ended runs on for a moment, and a web view that joins it does not open or dies with it. The folder holds nothing
/// that the user would miss, and a later app takes it again once it is free. The system can also refuse to remove the
/// file of a folder. This logs the first refusal and goes on to the next folder. A second refusal is returned, because
/// each further folder would then most likely meet one too. On Windows, where no web view opens when it cannot write to
/// its folder, this makes the folder, and an error names it.
pub(crate) fn FreeFolder(disk: &impl IDisk, folders: &Path) -> Result<PathBuf, Box<dyn Error>> {
    let mut number = 1_u32;
    let mut isRefused = false;

    let folder = loop {
        let folder = folders.join(number.to_string());

        match disk.Remove(&folder.join(_browserLock)) {
            Ok(true) => break folder,
            Ok(false) => {}
            Err(failure) if isRefused => return Err(failure),
            Err(failure) => {
                error!("{failure}");
                isRefused = true;
            }
        }

        number += 1;
    };

    if cfg!(windows) {
        disk.MakeFolder(&folder)?;
    }

    Ok(folder)
}