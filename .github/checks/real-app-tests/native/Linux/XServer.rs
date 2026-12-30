//! A connection to the X server.

use std::error::Error;
use x11rb::COPY_DEPTH_FROM_PARENT;
use x11rb::connection::Connection as _;
use x11rb::errors::{ReplyError, ReplyOrIdError};
use x11rb::protocol::xproto::{ConnectionExt as _, CreateWindowAux, WindowClass};
use x11rb::rust_connection::RustConnection;

/// A connection of its own, beside that of GTK.
pub(super) struct XServer {
    /// The connection.
    pub Connection: RustConnection,
    /// The window behind all others.
    pub Root: u32,
}

impl XServer {
    /// Connects to the X server that DISPLAY names.
    pub(super) fn Open() -> Result<Self, Box<dyn Error>> {
        let (connection, screen) = RustConnection::connect(None)?;
        let root = connection
            .setup()
            .roots
            .get(screen)
            .ok_or("The X server has no screen.")?
            .root;
        Ok(Self {
            Connection: connection,
            Root: root,
        })
    }

    /// The number of the name.
    pub(super) fn Atom(&self, name: &str) -> Result<u32, ReplyError> {
        Ok(self.Connection.intern_atom(false, name.as_bytes())?.reply()?.atom)
    }

    /// Makes a window that never shows.
    pub(super) fn HiddenWindow(&self, settings: &CreateWindowAux) -> Result<u32, ReplyOrIdError> {
        let window = self.Connection.generate_id()?;
        let class = WindowClass::INPUT_OUTPUT;
        let depth = COPY_DEPTH_FROM_PARENT;
        self.Connection
            .create_window(depth, window, self.Root, 0, 0, 1, 1, 0, class, 0, settings)?;
        Ok(window)
    }
}