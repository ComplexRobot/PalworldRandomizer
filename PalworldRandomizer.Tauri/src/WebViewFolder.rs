//! The folder for the data of the web view.

use crate::IDisk::IDisk;
use crate::IErrorLog::IErrorLog;
use std::error::Error;
use std::fs::File;
use std::path::{Path, PathBuf};
use std::thread;
use std::time::{Duration, Instant};
use tauri_plugin_log::log::error;

/// The file in a folder that the app which uses the folder keeps locked. The system unlocks it when the app ends, also
/// when the app was killed.
const _appLock: &str = "AppLock";

/// The file in a folder on Windows that exists while a browser process of WebView2 uses the folder.
const _browserLock: &str = "EBWebView/lockfile";

/// The time in which the browser process of an app that ended has to leave the folder. It mostly takes a fifth of a
/// second. While the processor was busy with other work it took up to 11 seconds, and seldom more than 40.
const _leaveLimit: Duration = Duration::from_secs(60);

/// The time between two looks at the folder.
const _pause: Duration = Duration::from_millis(20);

/// What the error log says when the browser process does not leave the folder in time.
const _notLeft: &str = "WebView2 does not leave the folder with the stored settings. The page opens without them.";

/// The folder in which the web view of the app keeps what the page stores.
pub(crate) struct WebViewFolder {
    /// The path of the folder.
    _path: PathBuf,

    /// The locked file, or none on the systems where running apps share a folder.
    _lock: Option<File>,
}

impl WebViewFolder {
    /// Takes the first numbered folder in `folders`, which holds what the page stored at the last start. On Windows it
    /// is the first one that no running app has taken. A web view does not open there while the browser process of an
    /// app that ended still uses the folder, or dies with it, so this waits until the process has left. Takes the next
    /// folder when that takes too long, and says so in the log.
    pub(crate) fn Take(disk: &impl IDisk, log: &impl IErrorLog, folders: &Path) -> Result<Self, Box<dyn Error>> {
        let mut number = 1_u32;

        loop {
            let folder = folders.join(number.to_string());

            if !cfg!(windows) {
                return Ok(Self {
                    _path: folder,
                    _lock: None,
                });
            }

            if let Some(lock) = disk.Lock(&folder.join(_appLock))? {
                if IsLeft(disk, &folder) {
                    return Ok(Self {
                        _path: folder,
                        _lock: Some(lock),
                    });
                }

                log.Append(_notLeft);
            }

            number += 1;
        }
    }

    /// The path of the folder.
    pub(crate) fn Path(&self) -> &Path {
        &self._path
    }

    /// Lets the next app take the folder, although this one still runs for a moment.
    pub(crate) fn Release(&self) {
        if let Some(Err(failure)) = self._lock.as_ref().map(File::unlock) {
            error!("{failure}");
        }
    }
}

/// Waits until no browser process of WebView2 uses the folder. Returns whether that came in time.
fn IsLeft(disk: &impl IDisk, folder: &Path) -> bool {
    let start = Instant::now();
    let browserLock = folder.join(_browserLock);

    while disk.Holds(&browserLock) {
        if start.elapsed() > _leaveLimit {
            return false;
        }

        thread::sleep(_pause);
    }

    true
}