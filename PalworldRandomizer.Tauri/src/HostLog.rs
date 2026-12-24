//! The log to which the host and its page write.

use std::panic::set_hook;
use std::path::PathBuf;
use tauri::plugin::TauriPlugin;
use tauri::{AppHandle, Wry};
use tauri_plugin_log::log::{Level, LevelFilter, error};
use tauri_plugin_log::{Builder, RotationStrategy, Target, TargetKind, TimezoneStrategy};

/// The name of the error log, to which the plugin adds the ending .log.
const _errorLog: &str = "errors";

/// The size in bytes at which the plugin puts an error log aside, with the time in its name, and begins a new one.
const _mostBytes: u128 = 1_000_000;

/// How many of the error logs put aside stay. Another open app goes on writing to one of them for a while.
const _oldLogs: usize = 2;

/// Opens the log. It writes each line to the standard output, and each error also to the error log in the folder. A
/// panic is an error too. When the error log cannot be opened, the standard output says why and the app goes on.
pub(crate) fn Open(app: &AppHandle, folder: PathBuf) -> tauri::Result<()> {
    if let Err(failure) = app.plugin(NewLog([Target::new(TargetKind::Stdout), ErrorLog(folder)])) {
        app.plugin(NewLog([Target::new(TargetKind::Stdout)]))?;
        error!("{failure}");
    }

    set_hook(Box::new(|failure| error!("{failure}")));
    Ok(())
}

/// The log that writes to the targets.
fn NewLog(targets: impl IntoIterator<Item = Target>) -> TauriPlugin<Wry> {
    Builder::new()
        .clear_format()
        .level(LevelFilter::Info)
        .max_file_size(_mostBytes)
        .rotation_strategy(RotationStrategy::KeepSome(_oldLogs))
        .targets(targets)
        .build()
}

/// The present time in UTC, as an entry of the error log tells it.
fn Time() -> String {
    let now = TimezoneStrategy::UseUtc.get_now();
    let (day, hour, minute, second) = (now.date(), now.hour(), now.minute(), now.second());
    format!("{day} {hour:02}:{minute:02}:{second:02}Z")
}

/// The error log in the folder. An entry is the time, the text of the error on the next line and two empty lines.
fn ErrorLog(folder: PathBuf) -> Target {
    let file = TargetKind::Folder {
        path: folder,
        file_name: Some(_errorLog.to_owned()),
    };
    Target::new(file)
        .filter(|line| line.level() == Level::Error)
        .format(|entry, text, _| {
            entry.finish(format_args!("{}\n{text}\n\n", Time()));
        })
}