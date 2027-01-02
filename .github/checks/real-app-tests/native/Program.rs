//! What the program beside the app does on each system.

#[cfg(target_os = "linux")]
use crate::Linux::DragSource;
#[cfg(target_os = "macos")]
use crate::Mac::{DragSource, SafariHelper, SystemAlert};
#[cfg(target_os = "windows")]
use crate::Windows::{Dump, Helper, Picture};
#[cfg(not(target_os = "linux"))]
use std::env::args;
use std::error::Error;
#[cfg(target_os = "windows")]
use windows::Win32::UI::HiDpi::{DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2, SetProcessDpiAwarenessContext};

/// The word that adds the memory of the process to a dump, as WindowsStateSource.ts knows it.
#[cfg(target_os = "windows")]
const _withMemory: &str = "memory";

/// The word before the number of the process that shows the alerts.
#[cfg(target_os = "macos")]
const _alerts: &str = "alerts";

/// The failure of a start with arguments that mean nothing here.
#[cfg(not(target_os = "linux"))]
fn Unknown(values: &[String]) -> Box<dyn Error> {
    format!("The program does not know what to do with {values:?}.").into()
}

/// Shows the window from which the driver drags, until the driver ends.
#[cfg(target_os = "linux")]
pub fn Run() -> Result<(), Box<dyn Error>> {
    DragSource::Run()
}

/// Refuses the alerts about local networks when it gets the word _alerts and the number of the process that shows
/// them. With a text and the title of a button behind them, presses that button on the alerts with the text. Helps the
/// driver with Safari until the driver ends when it gets the number of its process alone. Shows the window from which
/// the driver drags without any argument.
#[cfg(target_os = "macos")]
pub fn Run() -> Result<(), Box<dyn Error>> {
    let values = args().skip(1).collect::<Vec<_>>();

    match values.as_slice() {
        [] => DragSource::Run(),
        [safari] => SafariHelper::Run(safari.parse()?),
        [word, alerts] if word == _alerts => SystemAlert::Refuse(alerts.parse()?),
        [word, alerts, text, title] if word == _alerts => SystemAlert::Press(alerts.parse()?, text, title),
        _ => Err(Unknown(&values)),
    }
}

/// Saves a picture of the screen when it gets the path of a file. Writes a dump of a process when the number of the
/// process follows, with the memory of the process when the word _withMemory follows that. Tells the driver of the
/// windows of the app and sends input until the driver ends without any argument.
#[cfg(target_os = "windows")]
pub fn Run() -> Result<(), Box<dyn Error>> {
    // SAFETY: The program has no window yet, whose scale the call could change.
    unsafe {
        SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)?;
    }

    let values = args().skip(1).collect::<Vec<_>>();

    match values.as_slice() {
        [] => Helper::Run(),
        [file] => Picture::Save(file),
        [file, number] => Dump::Save(number.parse()?, file, false),
        [file, number, word] if word == _withMemory => Dump::Save(number.parse()?, file, true),
        _ => Err(Unknown(&values)),
    }
}