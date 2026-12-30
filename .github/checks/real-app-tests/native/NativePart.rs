//! The native part of the tests of the real app, which hears the system's events and sends input. On Linux and macOS,
//! the system loads this library into the released app, which stays as it is, and the probe in it tells the driver of
//! the windows and runs scripts in the page. The program beside the app takes its code from here too.
//!
//! The driver sends each order on a line, with a letter, a number and what the order needs, and gets a line of JSON
//! with the number. A line of JSON without a number tells of a change.

mod Answer;
mod Clock;
mod Dialog;
mod DragOffer;
mod Driver;
mod InputStep;
mod LastTold;
#[cfg(target_os = "linux")]
mod Linux;
#[cfg(target_os = "macos")]
mod Mac;
mod Order;
#[cfg(unix)]
mod Probing;
pub mod Program;
mod SourceWord;
mod WindowState;
#[cfg(target_os = "windows")]
mod Windows;