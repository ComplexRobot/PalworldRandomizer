//! The native part of the tests of the real app, which hears the system's events and sends input. On Linux and macOS,
//! the system loads this library into the released app, which stays as it is, and the probe in it tells the driver of
//! the windows and runs scripts in the page. The program beside the app takes its code from here too.
//!
//! The probes, the program beside the app on Windows and the one beside Safari take their orders as `Order` reads them,
//! and answer each with a line of JSON that has its number. A line of JSON without a number tells of a change. The
//! window of the drags on Linux and macOS takes the orders of `DragOffer` and tells the words of `SourceWord`.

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
mod MouseButton;
mod Order;
mod Point;
#[cfg(unix)]
mod ProbeOrder;
#[cfg(unix)]
mod Probing;
pub mod Program;
mod SourceWord;
mod WindowState;
#[cfg(target_os = "windows")]
mod Windows;