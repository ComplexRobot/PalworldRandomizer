//! The folder for the data of the web view.

use crate::IDisk::IDisk;
use std::error::Error;
use std::path::{Path, PathBuf};

/// The file in a folder on Windows that the browser process of WebView2 which uses the folder holds open. A computer
/// that loses its power leaves the file behind.
const _browserLock: &str = "EBWebView/lockfile";

/// The first numbered folder in `folders` that no browser process of WebView2 uses. The browser process of an app that
/// ended runs on for a moment, and a web view that joins it does not open or dies with it. The folder holds nothing
/// that the user would miss, and a later app takes it again once it is free. On Windows, where no web view opens when
/// it cannot write to its folder, this makes the folder, and an error names it.
pub(crate) fn FreeFolder(disk: &impl IDisk, folders: &Path) -> Result<PathBuf, Box<dyn Error>> {
    let mut number = 1_u32;
    let mut folder = folders.join(number.to_string());

    while !disk.Remove(&folder.join(_browserLock)) {
        number += 1;
        folder = folders.join(number.to_string());
    }

    if cfg!(windows) {
        disk.MakeFolder(&folder)?;
    }

    Ok(folder)
}