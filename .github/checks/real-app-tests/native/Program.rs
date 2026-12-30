//! What the program beside the app does on each system.

#[cfg(target_os = "linux")]
use crate::Linux::DragSource;
#[cfg(target_os = "macos")]
use crate::Mac::{DragSource, SafariHelper};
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

/// Helps the driver with Safari when the program gets the number of its process, and shows the window from which the
/// driver drags otherwise, until the driver ends.
#[cfg(target_os = "macos")]
pub fn Run() -> Result<(), Box<dyn Error>> {
    match args().nth(1) {
        Some(safari) => SafariHelper::Run(safari.parse()?),
        None => DragSource::Run(),
    }
}

/// Tells the driver of the windows of the app and sends input, until the driver ends.
#[cfg(target_os = "windows")]
pub fn Run() -> Result<(), Box<dyn Error>> {
    Helper::Run()
}