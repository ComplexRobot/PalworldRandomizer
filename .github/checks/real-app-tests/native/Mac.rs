//! The native part on macOS: the probe, which DYLD_INSERT_LIBRARIES brings into the app, the window of the drags, the
//! program beside Safari and what refuses an alert of the system.

mod Control;
pub mod DragSource;
mod Input;
mod InputWatch;
mod MacWindowState;
mod MainTimer;
mod Method;
pub mod NetworkAlert;
mod Preload;
mod Probe;
mod SafariDialog;
pub mod SafariHelper;
mod SafariOrder;
mod TakenEvent;