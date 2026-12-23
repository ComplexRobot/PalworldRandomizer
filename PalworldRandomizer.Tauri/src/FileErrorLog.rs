//! The error log as a file.

use std::error::Error;
use std::fs::{OpenOptions, create_dir_all};
use std::io::Write;

use tauri::{AppHandle, Manager};
use tauri_plugin_log::log::error;
use time::OffsetDateTime;
use time::format_description::well_known::Rfc3339;

use crate::IErrorLog::IErrorLog;

/// The folder for the data of the app's process, in the folder that the system keeps for the data of all apps.
const _folder: &str = "Palworld-Randomizer";

/// The name of the file.
const _file: &str = "error-log.txt";

/// The file to which the app's process adds the errors of the page. The host writes to it by itself, because the page
/// that reaches the process does not run, and because a computer can lack the .NET that a process needs.
pub(crate) struct FileErrorLog {
    /// The app.
    pub(crate) _app: AppHandle,
}

impl FileErrorLog {
    /// Adds the entry to the file in the form that the app's process gives it: the time, the text and empty lines.
    fn Write(&self, text: &str) -> Result<(), Box<dyn Error>> {
        let folder = self._app.path().local_data_dir()?.join(_folder);
        create_dir_all(&folder)?;
        let time = OffsetDateTime::now_utc().format(&Rfc3339)?;
        let mut file = OpenOptions::new().create(true).append(true).open(folder.join(_file))?;
        file.write_all(format!("{time}\n{text}\n\n\n").as_bytes())?;
        Ok(())
    }
}

impl IErrorLog for FileErrorLog {
    /// Writes the text to the standard output of the host too, and there also why the file got none.
    fn Append(&self, text: &str) {
        error!("{text}");

        if let Err(failure) = self.Write(text) {
            error!("{failure}");
        }
    }
}