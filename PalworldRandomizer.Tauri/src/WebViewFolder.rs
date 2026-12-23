//! The folder for the data of the web view.

use std::path::{Path, PathBuf};
use std::thread;
use std::time::{Duration, Instant};

use crate::IDisk::IDisk;

/// The file in the folder of a web view on Windows that exists while a browser process of WebView2 uses the folder.
const _browserLock: &str = "EBWebView/lockfile";

/// The time in which the browser process of a closed app has to end.
const _endLimit: Duration = Duration::from_secs(3);

/// The time between two looks at the folder.
const _pause: Duration = Duration::from_millis(20);

/// The first numbered folder in `folders` that no browser process of WebView2 uses. The browser process of a closed or
/// killed app runs on for a moment, and a web view that joins it does not open or dies with it. Waits a
/// moment for the first folder, because it holds what the page stored at the last start.
pub(crate) fn FreeFolder(disk: &impl IDisk, folders: &Path) -> PathBuf {
    let start = Instant::now();
    let mut number = 1_u32;
    let mut folder = folders.join(number.to_string());

    while disk.Holds(&folder.join(_browserLock)) && start.elapsed() < _endLimit {
        thread::sleep(_pause);
    }

    while disk.Holds(&folder.join(_browserLock)) {
        number += 1;
        folder = folders.join(number.to_string());
    }

    folder
}