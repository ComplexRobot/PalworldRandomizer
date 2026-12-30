//! What the X server says of the window of the app.

use crate::Linux::XServer::XServer;
use crate::WindowState::WindowState;
use std::error::Error;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use x11rb::errors::ReplyError;
use x11rb::protocol::xproto::CreateWindowAux;

/// Asks the X server about the window. The main thread of the app does that, over a connection of its own.
pub(super) struct AppWindow {
    /// The connection.
    _server: XServer,
    /// A window that never shows.
    _hidden: u32,
    /// The property with the window in front.
    _active: u32,
    /// The property with the states of a window.
    _states: u32,
    /// The two states of a maximized window. One that fills half of the screen has only that of its height.
    _maximized: [u32; 2],
    /// The state of a minimized window.
    _minimized: u32,
    /// Whether the probe holds a button of Mutter's pointer. The X server knows of no drag of a window by Mutter.
    _isButtonDown: Arc<AtomicBool>,
}

impl AppWindow {
    /// Connects to the X server. The value tells whether the probe holds a button of Mutter's pointer.
    pub(super) fn Open(isButtonDown: Arc<AtomicBool>) -> Result<Self, Box<dyn Error>> {
        let server = XServer::Open()?;
        Ok(Self {
            _hidden: server.HiddenWindow(&CreateWindowAux::new())?,
            _active: server.Atom("_NET_ACTIVE_WINDOW")?,
            _states: server.Atom("_NET_WM_STATE")?,
            _maximized: [
                server.Atom("_NET_WM_STATE_MAXIMIZED_VERT")?,
                server.Atom("_NET_WM_STATE_MAXIMIZED_HORZ")?,
            ],
            _minimized: server.Atom("_NET_WM_STATE_HIDDEN")?,
            _isButtonDown: isButtonDown,
            _server: server,
        })
    }

    /// The state of the window now, without what only GTK knows.
    pub(super) fn State(&self, window: u32) -> Result<WindowState, ReplyError> {
        let server = &self._server;
        let states = server.Property(window, self._states)?;
        let active = server.WindowInFront(self._active)?;
        let (left, top, width, height) = server.PlaceOf(window)?;
        Ok(WindowState {
            Left: left.into(),
            Top: top.into(),
            Width: width.into(),
            Height: height.into(),
            IsVisible: server.IsShown(window)?,
            IsActive: active == Some(window),
            IsMaximized: self._maximized.iter().all(|state| states.contains(state)),
            IsMinimized: states.contains(&self._minimized),
            IsMouseHeld: self._isButtonDown.load(Ordering::Relaxed) || server.IsMouseGrabbed(self._hidden)?,
            LeastSize: server.LeastSize(window)?,
            ..WindowState::default()
        })
    }
}