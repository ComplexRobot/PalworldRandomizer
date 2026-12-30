//! What the program beside the app does on each system.

#[cfg(target_os = "linux")]
use crate::Linux::DragSource;
#[cfg(target_os = "macos")]
use crate::Mac::{DragSource, SafariHelper, SystemAlert};
#[cfg(target_os = "windows")]
use crate::Windows::Helper;
#[cfg(target_os = "macos")]
use std::env::args;
use std::error::Error;

/// Shows the window from which the driver drags, until the driver ends.
#[cfg(target_os = "linux")]
pub fn Run() -> Result<(), Box<dyn Error>> {
    DragSource::Run()
}

/// Refuses the alerts about local networks when it gets the word "alerts" and the number of the process that shows
/// them. With a text and the title of a button behind them, presses that button on the alerts with the text. Helps the
/// driver with Safari until the driver ends when it gets the number of its process alone. Shows the window from which
/// the driver drags without any argument.
#[cfg(target_os = "macos")]
pub fn Run() -> Result<(), Box<dyn Error>> {
    let values = args().skip(1).collect::<Vec<_>>();

    match values.as_slice() {
        [] => DragSource::Run(),
        [safari] => SafariHelper::Run(safari.parse()?),
        [_, alerts, text, title] => SystemAlert::Press(alerts.parse()?, text, title),
        [_, alerts, ..] => SystemAlert::Refuse(alerts.parse()?),
    }
}

/// Tells the driver of the windows of the app and sends input, until the driver ends.
#[cfg(target_os = "windows")]
pub fn Run() -> Result<(), Box<dyn Error>> {
    Helper::Run()
}