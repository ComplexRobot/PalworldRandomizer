//! The pointer of Mutter.

use crate::Linux::XServer::XServer;
use gtk::gio::{BusType, Cancellable, DBusCallFlags, DBusConnection, bus_get_sync};
use gtk::glib::{Error as GlibError, Variant};
use gtk::prelude::*;
use std::error::Error;
use std::thread::sleep;
use std::time::Duration;
use x11rb::errors::ReplyError;
use x11rb::protocol::xproto::ConnectionExt as _;

/// The name of Mutter's interface for remote desktops.
const _interface: &str = "org.gnome.Mutter.RemoteDesktop";

/// The object of that interface.
const _path: &str = "/org/gnome/Mutter/RemoteDesktop";

/// The interface of a session.
const _session: &str = "org.gnome.Mutter.RemoteDesktop.Session";

/// The most milliseconds of a call.
const _callLimit: i32 = 5000;

/// A way that is longer than any screen.
const _far: i32 = 10000;

/// The most looks at the place of the pointer.
const _lookLimit: i32 = 1000;

/// The number of looks after which the pointer goes to its place again.
const _looksOfMove: i32 = 25;

/// The time between two looks.
const _lookPause: Duration = Duration::from_millis(2);

/// The pointer that Mutter's interface for remote desktops gives.
pub(super) struct MutterPointer {
    /// The bus on which Mutter listens.
    _bus: DBusConnection,
    /// The path of the session.
    _path: String,
    /// The distance of the pointer from the left side of the screen.
    _left: i32,
    /// The distance from the top.
    _top: i32,
    /// The number of buttons that are down.
    _held: i32,
}

impl MutterPointer {
    /// Starts a session.
    pub(super) fn Open() -> Result<Self, Box<dyn Error>> {
        let mut pointer = Self {
            _bus: bus_get_sync(BusType::Session, Cancellable::NONE)?,
            _path: _path.to_owned(),
            _left: 0,
            _top: 0,
            _held: 0,
        };
        let answer = pointer.Call(_interface, "CreateSession", None)?;
        pointer._path = answer
            .child_value(0)
            .str()
            .ok_or("Mutter started no session.")?
            .to_owned();
        pointer.Call(_session, "Start", None)?;
        Ok(pointer)
    }

    /// Moves the pointer to the point of the screen. One that already stands there goes to the pixel beside it first,
    /// because Mutter can take the moves to the corner and back as one that ends where it began, and then tells Xwayland
    /// nothing.
    pub(super) fn Move(&mut self, server: &XServer, left: i32, top: i32) -> Result<(), Box<dyn Error>> {
        if self._held > 0_i32 {
            self.MoveBy(left - self._left, top - self._top)?;
        } else {
            if PlaceNow(server)? == (left, top) {
                self.MoveFromCorner(server, (left - 1).abs(), top)?;
            }

            self.MoveFromCorner(server, left, top)?;
        }

        (self._left, self._top) = (left, top);
        Ok(())
    }

    /// Presses the button, or releases it. Linux has numbers of its own for the buttons.
    pub(super) fn Press(&mut self, button: u8, isDown: bool) -> Result<(), GlibError> {
        let code: i32 = match button {
            1 => 0x110,
            2 => 0x112,
            _ => 0x111,
        };
        self._held += if isDown { 1_i32 } else { -1_i32 };
        self.Call(_session, "NotifyPointerButton", Some(&(code, isDown).to_variant()))?;
        Ok(())
    }

    /// Moves the pointer through the corner of the screen to the point until the X server has it there. Xwayland knows a
    /// new pointer only after a moment.
    fn MoveFromCorner(&self, server: &XServer, left: i32, top: i32) -> Result<(), Box<dyn Error>> {
        for look in 0_i32.._lookLimit {
            if look % _looksOfMove == 0_i32 {
                self.MoveBy(-_far, -_far)?;
                self.MoveBy(left, top)?;
            }

            sleep(_lookPause);

            if PlaceNow(server)? == (left, top) {
                return Ok(());
            }
        }

        Err(format!("Mutter does not move the pointer to {left}, {top}.").into())
    }

    /// Moves the pointer by the distance, because the interface takes no place.
    fn MoveBy(&self, right: i32, down: i32) -> Result<(), GlibError> {
        let way = (f64::from(right), f64::from(down)).to_variant();
        self.Call(_session, "NotifyPointerMotionRelative", Some(&way))?;
        Ok(())
    }

    /// Calls the method of the present path and gives its answer.
    fn Call(&self, interface: &str, method: &str, values: Option<&Variant>) -> Result<Variant, GlibError> {
        let (name, path, flags) = (Some(_interface), &self._path, DBusCallFlags::NONE);
        self._bus.call_sync(
            name,
            path,
            interface,
            method,
            values,
            None,
            flags,
            _callLimit,
            Cancellable::NONE,
        )
    }
}

/// Where the X server has the pointer.
fn PlaceNow(server: &XServer) -> Result<(i32, i32), ReplyError> {
    let place = server.Connection.query_pointer(server.Root)?.reply()?;
    Ok((place.root_x.into(), place.root_y.into()))
}