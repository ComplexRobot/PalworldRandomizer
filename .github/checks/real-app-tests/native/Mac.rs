//! The native part on macOS: the probe, which DYLD_INSERT_LIBRARIES brings into the app, the window of the drags and
//! the program beside Safari.

mod Control;
pub mod DragSource;
mod Input;
mod MacWindowState;
mod Preload;
mod Probe;
mod SafariDialog;
pub mod SafariHelper;