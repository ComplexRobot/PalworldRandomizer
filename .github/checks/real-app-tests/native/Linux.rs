//! The native part on Linux: the probe, which LD_PRELOAD brings into the app, and the window of the drags.

mod AppWindow;
mod Dialogs;
pub mod DragSource;
mod Input;
mod MutterPointer;
mod Preload;
mod Probe;
mod WindowManager;
mod XServer;