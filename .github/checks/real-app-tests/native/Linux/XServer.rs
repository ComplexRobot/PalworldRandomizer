//! A connection to the X server.

use std::error::Error;
use x11rb::connection::Connection as _;
use x11rb::errors::{ConnectionError, ReplyError, ReplyOrIdError};
use x11rb::properties::WmSizeHints;
use x11rb::protocol::Event;
use x11rb::protocol::xproto::{
    AtomEnum, ClientMessageEvent, ConnectionExt as _, CreateWindowAux, EventMask, GrabMode, GrabStatus, Keysym,
    MapState, WindowClass,
};
use x11rb::protocol::xtest::ConnectionExt as _;
use x11rb::rust_connection::RustConnection;
use x11rb::wrapper::ConnectionExt as _;
use x11rb::{COPY_DEPTH_FROM_PARENT, CURRENT_TIME, NONE};

/// The most values of a property that count.
const _valueLimit: u32 = 64;

/// The size of a value in a message.
const _valueBits: u8 = 32;

/// A connection of its own, beside that of GTK.
pub(super) struct XServer {
    /// The connection.
    _connection: RustConnection,
    /// The window behind all others.
    _root: u32,
    /// The property of that window with the window in front.
    _active: u32,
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
            _active: AtomOn(&connection, "_NET_ACTIVE_WINDOW")?,
            _connection: connection,
            _root: root,
        })
    }

    /// Lets no program hold up the input that this connection sends.
    pub(super) fn PassGrabs(&self) -> Result<(), ReplyError> {
        self._connection.xtest_grab_control(true)?.check()
    }

    /// Sends the event with its button or key, or with its place, as a mouse or a keyboard does.
    pub(super) fn Fake(&self, event: u8, detail: u8, (left, top): (i16, i16)) -> Result<(), ConnectionError> {
        self._connection
            .xtest_fake_input(event, detail, 0, self._root, left, top, 0)?;
        Ok(())
    }

    /// Hands over what waits here.
    pub(super) fn Flush(&self) -> Result<(), ConnectionError> {
        self._connection.flush()
    }

    /// Returns once the X server handled everything before this call.
    pub(super) fn Sync(&self) -> Result<(), ReplyError> {
        self._connection.sync()
    }

    /// The code of the first key, and what each key gives, by its number of modifiers.
    pub(super) fn Keys(&self) -> Result<(u8, Vec<Vec<Keysym>>), ReplyError> {
        let setup = self._connection.setup();
        let (first, count) = (setup.min_keycode, setup.max_keycode - setup.min_keycode + 1);
        let mapping = self._connection.get_keyboard_mapping(first, count)?.reply()?;
        let keys = mapping.keysyms.chunks(mapping.keysyms_per_keycode.into());
        Ok((first, keys.map(<[Keysym]>::to_vec).collect()))
    }

    /// Where the pointer is.
    pub(super) fn PointerPlace(&self) -> Result<(i32, i32), ReplyError> {
        let place = self._connection.query_pointer(self._root)?.reply()?;
        Ok((place.root_x.into(), place.root_y.into()))
    }

    /// Whether a program holds the mouse, so that a press goes to that program alone. The X server never gives the
    /// mouse to a window that does not show, and says so only while no program holds it.
    pub(super) fn IsMouseGrabbed(&self, hidden: u32) -> Result<bool, ReplyError> {
        let (mask, mode) = (EventMask::NO_EVENT, GrabMode::ASYNC);
        let answer = self
            ._connection
            .grab_pointer(false, hidden, mask, mode, mode, NONE, NONE, CURRENT_TIME)?;
        Ok(answer.reply()?.status != GrabStatus::NOT_VIEWABLE)
    }

    /// Whether the window shows.
    pub(super) fn IsShown(&self, window: u32) -> Result<bool, ReplyError> {
        let attributes = self._connection.get_window_attributes(window)?.reply()?;
        Ok(attributes.map_state == MapState::VIEWABLE)
    }

    /// The least width and height that the window tells its manager, if it tells any.
    pub(super) fn LeastSize(&self, window: u32) -> Result<Option<(i32, i32)>, ReplyError> {
        let hints = WmSizeHints::get_normal_hints(&self._connection, window)?.reply()?;
        Ok(hints.and_then(|hints| hints.min_size))
    }

    /// Whether a program has the selection.
    pub(super) fn IsOwned(&self, selection: u32) -> Result<bool, ReplyError> {
        Ok(self._connection.get_selection_owner(selection)?.reply()?.owner != NONE)
    }

    /// Sends the request of the window to the program that manages the windows.
    pub(super) fn AskManager(&self, window: u32, request: u32) -> Result<(), ConnectionError> {
        let request = ClientMessageEvent::new(_valueBits, window, request, [0; 5]);
        let mask = EventMask::SUBSTRUCTURE_NOTIFY | EventMask::SUBSTRUCTURE_REDIRECT;
        self._connection.send_event(false, self._root, mask, request)?;
        self._connection.flush()
    }

    /// The next event for a window of this connection, or none so far.
    pub(super) fn NextEvent(&self) -> Result<Option<Event>, ConnectionError> {
        self._connection.poll_for_event()
    }

    /// The number of the name.
    pub(super) fn Atom(&self, name: &str) -> Result<u32, ReplyError> {
        AtomOn(&self._connection, name)
    }

    /// The numbers in the property of the window.
    pub(super) fn Property(&self, window: u32, name: u32) -> Result<Vec<u32>, ReplyError> {
        let reply = self
            ._connection
            .get_property(false, window, name, AtomEnum::ANY, 0, _valueLimit)?
            .reply()?;
        Ok(reply.value32().into_iter().flatten().collect())
    }

    /// The window in front, which a property of the window behind all others tells, or none.
    pub(super) fn WindowInFront(&self) -> Result<Option<u32>, ReplyError> {
        Ok(self.Property(self._root, self._active)?.first().copied())
    }

    /// The distance of the window from the left side and the top of the screen, its width and its height.
    pub(super) fn PlaceOf(&self, window: u32) -> Result<(i16, i16, u16, u16), ReplyError> {
        let size = self._connection.get_geometry(window)?;
        let corner = self._connection.translate_coordinates(window, self._root, 0, 0)?;
        let (size, corner) = (size.reply()?, corner.reply()?);
        Ok((corner.dst_x, corner.dst_y, size.width, size.height))
    }

    /// Makes a window that never shows.
    pub(super) fn HiddenWindow(&self, settings: &CreateWindowAux) -> Result<u32, ReplyOrIdError> {
        let window = self._connection.generate_id()?;
        let class = WindowClass::INPUT_OUTPUT;
        let depth = COPY_DEPTH_FROM_PARENT;
        self._connection
            .create_window(depth, window, self._root, 0, 0, 1, 1, 0, class, 0, settings)?;
        Ok(window)
    }
}

/// The number of the name on the connection.
fn AtomOn(connection: &RustConnection, name: &str) -> Result<u32, ReplyError> {
    Ok(connection.intern_atom(false, name.as_bytes())?.reply()?.atom)
}