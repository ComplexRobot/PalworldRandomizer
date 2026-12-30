//! The native part on macOS: the probe, which DYLD_INSERT_LIBRARIES brings into the app, the window of the drags, the
//! program beside Safari and what presses the buttons of the alerts of the system.

mod Control;
pub mod DragSource;
mod Input;
mod InputWatch;
mod MacWindowState;
mod MainTimer;
mod Method;
mod Preload;
mod Probe;
mod SafariDialog;
pub mod SafariHelper;
mod SafariOrder;
pub mod SystemAlert;
mod TakenEvent;