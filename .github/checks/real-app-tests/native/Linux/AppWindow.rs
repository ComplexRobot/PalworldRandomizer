//! What the X server says of the window of the app.

use crate::Linux::XServer::XServer;
use crate::WindowState::WindowState;
use std::error::Error;
use x11rb::errors::ReplyError;
use x11rb::properties::WmSizeHints;
use x11rb::protocol::xproto::{
    AtomEnum, ConnectionExt as _, CreateWindowAux, EventMask, GrabMode, GrabStatus, MapState,
};
use x11rb::{CURRENT_TIME, NONE};

/// The most values of a property that count.
const _valueLimit: u32 = 64;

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
    /// The state of a maximized window.
    _maximized: u32,
    /// The state of a minimized window.
    _minimized: u32,
}

impl AppWindow {
    /// Connects to the X server.
    pub(super) fn Open() -> Result<Self, Box<dyn Error>> {
        let server = XServer::Open()?;
        Ok(Self {
            _hidden: server.HiddenWindow(&CreateWindowAux::new())?,
            _active: server.Atom("_NET_ACTIVE_WINDOW")?,
            _states: server.Atom("_NET_WM_STATE")?,
            _maximized: server.Atom("_NET_WM_STATE_MAXIMIZED_VERT")?,
            _minimized: server.Atom("_NET_WM_STATE_HIDDEN")?,
            _server: server,
        })
    }

    /// The state of the window now, without what only GTK knows.
    pub(super) fn State(&self, window: u32) -> Result<WindowState, ReplyError> {
        let server = &self._server.Connection;
        let size = server.get_geometry(window)?;
        let corner = server.translate_coordinates(window, self._server.Root, 0, 0)?;
        let attributes = server.get_window_attributes(window)?;
        let states = self.Property(window, self._states)?;
        let active = self.Property(self._server.Root, self._active)?;
        let (size, corner) = (size.reply()?, corner.reply()?);
        Ok(WindowState {
            Left: corner.dst_x.into(),
            Top: corner.dst_y.into(),
            Width: size.width.into(),
            Height: size.height.into(),
            IsVisible: attributes.reply()?.map_state == MapState::VIEWABLE,
            IsActive: active.first() == Some(&window),
            IsMaximized: states.contains(&self._maximized),
            IsMinimized: states.contains(&self._minimized),
            IsMouseHeld: self.IsMouseHeld()?,
            LeastSize: WmSizeHints::get_normal_hints(server, window)?
                .reply()?
                .and_then(|hints| hints.min_size),
            ..WindowState::default()
        })
    }

    /// The numbers in the property of the window.
    fn Property(&self, window: u32, name: u32) -> Result<Vec<u32>, ReplyError> {
        let server = &self._server.Connection;
        let reply = server
            .get_property(false, window, name, AtomEnum::ANY, 0, _valueLimit)?
            .reply()?;
        Ok(reply.value32().into_iter().flatten().collect())
    }

    /// Whether a program holds the mouse, so that a press goes to that program alone. The X server never gives the mouse
    /// to a window that does not show, and says so only while no program holds it.
    fn IsMouseHeld(&self) -> Result<bool, ReplyError> {
        let (mask, mode) = (EventMask::NO_EVENT, GrabMode::ASYNC);
        let server = &self._server.Connection;
        let answer = server.grab_pointer(false, self._hidden, mask, mode, mode, NONE, NONE, CURRENT_TIME)?;
        Ok(answer.reply()?.status != GrabStatus::NOT_VIEWABLE)
    }
}