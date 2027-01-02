//! What the driver learns of the windows of the app.

use crate::Dialog::Dialog;
use serde::Serialize;

/// The windows of the app now, with the names of IWindowState.ts. The numbers are those by which the input places the
/// pointer: pixels on Linux and Windows, and points on macOS.
#[derive(Default, PartialEq, Serialize)]
pub(crate) struct WindowState {
    /// The distance of the inside of the window from the left side of the screen.
    pub Left: i32,
    /// The distance from the top of the screen.
    pub Top: i32,
    /// The width of the inside of the window.
    pub Width: i32,
    /// The height.
    pub Height: i32,
    /// The title of the window.
    pub Title: String,
    /// Whether the window shows.
    pub IsVisible: bool,
    /// Whether the window is the one in front, which has the keys.
    pub IsActive: bool,
    /// Whether the window is maximized.
    pub IsMaximized: bool,
    /// Whether the window is minimized.
    pub IsMinimized: bool,
    /// Whether a press can go to another window than the one below the pointer: a button is down, the window moves with
    /// the pointer, or on Linux a program holds the mouse.
    pub IsMouseHeld: bool,
    /// Whether the system moves or sizes the window with the pointer, or none where the system does not tell that.
    pub IsDragged: Option<bool>,
    /// Whether the system counts the window as hung, or none where the system does not tell that.
    pub IsHung: Option<bool>,
    /// The least width and height of the window, where the system tells other programs of it.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub LeastSize: Option<(i32, i32)>,
    /// Whether the page fills the window. At the start it lies beside the splash, which would take a click.
    pub IsPageInPlace: bool,
    /// The number of open lists and menus of the system.
    pub PopUpCount: usize,
    /// The open dialogs and messages.
    pub Dialogs: Vec<Dialog>,
}