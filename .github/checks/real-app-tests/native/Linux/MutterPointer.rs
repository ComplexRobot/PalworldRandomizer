//! The pointer of Mutter.

use crate::Clock::Repeat;
use crate::Linux::XServer::XServer;
use crate::MouseButton::MouseButton;
use gtk::gio::{BusType, Cancellable, DBusCallFlags, DBusConnection, DBusSignalFlags, bus_get_sync};
use gtk::glib::{Error as GlibError, MainContext, Variant};
use gtk::prelude::*;
use std::cell::Cell;
use std::error::Error;
use std::mem::forget;
use std::rc::Rc;
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::thread::sleep;
use std::time::{Duration, Instant};

/// The name of Mutter's interface for remote desktops.
const _interface: &str = "org.gnome.Mutter.RemoteDesktop";

/// The object of that interface.
const _path: &str = "/org/gnome/Mutter/RemoteDesktop";

/// The interface of a session.
const _session: &str = "org.gnome.Mutter.RemoteDesktop.Session";

/// The name, the object and the interface through which Mutter tells a screen reader of each key that it handles.
const _keyMonitor: (&str, &str, &str) = (
    "org.freedesktop.a11y.Manager",
    "/org/freedesktop/a11y/Manager",
    "org.freedesktop.a11y.KeyboardMonitor",
);

/// The name of the only program that Mutter lets use that interface.
const _screenReader: &str = "org.gnome.Orca.KeyboardMonitor";

/// The name, the object and the interface of the bus itself.
const _busItself: (&str, &str, &str) = ("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus");

/// Takes a name on the bus from the program that has it, and leaves it to the next one that wants it.
const _shareName: u32 = 3;

/// The number of the left button on Linux.
const _leftCode: i32 = 0x110;

/// That of the right button.
const _rightCode: i32 = 0x111;

/// That of the middle button.
const _middleCode: i32 = 0x112;

/// The number of the key Pause on Linux. It marks a place among the input.
const _markKey: u32 = 119;

/// What that key gives.
const _markLetter: u32 = 0xFF13;

/// The longest wait until Mutter handled a mark, or lets the probe use the interface for screen readers.
const _markLimit: Duration = Duration::from_secs(5);

/// The time between two looks for a mark.
const _markPause: Duration = Duration::from_micros(200);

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
    /// Tells the main thread whether a button is down, until Mutter handled its release.
    _isButtonDown: Arc<AtomicBool>,
    /// Whether Mutter got no input since it handled the last mark.
    _isMet: bool,
    /// Whether Mutter can still move a window because of the input that it handled.
    _isMoving: bool,
    /// The number of marks that the probe sent.
    _sentCount: u32,
    /// The number of marks that Mutter handled.
    _handledCount: Rc<Cell<u32>>,
    /// Gets the signals of Mutter on this thread.
    _context: MainContext,
}

impl MutterPointer {
    /// Starts a session. The value tells the main thread whether a button is down.
    pub(super) fn Open(isButtonDown: Arc<AtomicBool>) -> Result<Self, Box<dyn Error>> {
        let bus = bus_get_sync(BusType::Session, Cancellable::NONE)?;
        let context = MainContext::new();
        let handledCount = Rc::new(Cell::new(0));
        let counted = Rc::clone(&handledCount);
        let (name, path, interface) = _keyMonitor;
        let subscription = context.with_thread_default(|| {
            let (name, interface, path) = (Some(name), Some(interface), Some(path));
            let flags = DBusSignalFlags::NONE;
            bus.subscribe_to_signal(name, interface, Some("KeyEvent"), path, None, flags, move |signal| {
                // The signal tells first whether the key went up. No other key comes to the probe.
                if signal.parameters.child_value(0).get() == Some(false) {
                    counted.set(counted.get() + 1);
                }
            })
        })?;
        // The end of the subscription would end the count, and the probe counts as long as the app runs.
        forget(subscription);
        let mut pointer = Self {
            _bus: bus,
            _path: _path.to_owned(),
            _left: 0,
            _top: 0,
            _held: 0,
            _isButtonDown: isButtonDown,
            _isMet: true,
            _isMoving: false,
            _sentCount: 0,
            _handledCount: handledCount,
            _context: context,
        };
        pointer.TakeMarkKey()?;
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
    /// because `MoveFromCorner` could otherwise return at its first look, before the pointer moved.
    pub(super) fn Move(&mut self, server: &XServer, left: i32, top: i32) -> Result<(), Box<dyn Error>> {
        self._isMet = false;

        if self._held > 0_i32 {
            self.MoveBy(left - self._left, top - self._top)?;
        } else {
            if server.PointerPlace()? == (left, top) {
                self.MoveFromCorner(server, (left - 1).abs(), top)?;
            }

            self.MoveFromCorner(server, left, top)?;
        }

        (self._left, self._top) = (left, top);
        Ok(())
    }

    /// Presses the button, or releases it.
    pub(super) fn Press(&mut self, button: MouseButton, isDown: bool) -> Result<(), GlibError> {
        let code = match button {
            MouseButton::Left => _leftCode,
            MouseButton::Middle => _middleCode,
            MouseButton::Right => _rightCode,
        };
        self._held += if isDown { 1_i32 } else { -1_i32 };
        self._isMet = false;

        if isDown {
            self._isButtonDown.store(true, Ordering::Relaxed);
        }

        self.Call(_session, "NotifyPointerButton", Some(&(code, isDown).to_variant()))?;
        Ok(())
    }

    /// Whether the last button went up and Mutter did not handle that yet.
    pub(super) fn IsReleasing(&self) -> bool {
        self._held == 0_i32 && self._isButtonDown.load(Ordering::Relaxed)
    }

    /// Returns once Mutter handled all input before this call, and tells the main thread of a release. Gives whether
    /// Mutter can still move a window because of that input, which it does only when it draws its next frame, until
    /// `NoteRest` tells that the window rests. Gives an error when Mutter does not handle the input in time.
    pub(super) fn Meet(&mut self) -> Result<bool, Box<dyn Error>> {
        if !self._isMet {
            self.SendMark()?;
            self.WaitForMarks()?;
            self._isMet = true;
            let isHeld = self._held > 0_i32;
            self._isMoving = isHeld;
            self._isButtonDown.store(isHeld, Ordering::Relaxed);
        }

        Ok(self._isMoving)
    }

    /// Notes that a window rests after the input that Mutter handled.
    pub(super) fn NoteRest(&mut self) {
        self._isMoving = false;
    }

    /// Has Mutter hand the key of the marks to the probe alone. Mutter allows that a moment after the probe has the
    /// name of the screen reader.
    fn TakeMarkKey(&self) -> Result<(), Box<dyn Error>> {
        let name = (_screenReader, _shareName).to_variant();
        self.CallAt(_busItself, "RequestName", Some(&name))?;
        let keys = (Vec::<u32>::new(), vec![(_markLetter, 0_u32)]).to_variant();
        Repeat(_markLimit, || self.CallAt(_keyMonitor, "SetKeyGrabs", Some(&keys)))?;
        Ok(())
    }

    /// Presses and releases the key of the marks. Mutter takes all input from one line, and gives the key to no window.
    fn SendMark(&mut self) -> Result<(), GlibError> {
        for isDown in [true, false] {
            let key = (_markKey, isDown).to_variant();
            self.Call(_session, "NotifyKeyboardKeycode", Some(&key))?;
        }

        self._sentCount += 1;
        Ok(())
    }

    /// Waits until Mutter handled every mark.
    fn WaitForMarks(&self) -> Result<(), Box<dyn Error>> {
        let end = Instant::now() + _markLimit;

        while self._handledCount.get() < self._sentCount {
            if Instant::now() > end {
                return Err(format!("Mutter did not handle the input within {_markLimit:?}.").into());
            }

            if !self._context.iteration(false) {
                sleep(_markPause);
            }
        }

        Ok(())
    }

    /// Moves the pointer through the corner of the screen to the point until the X server has it there. Xwayland knows
    /// a new pointer only after a moment, and hears of it only over a window that Mutter shows. Mutter can take two
    /// moves in a row as one, so a mark stands between them.
    fn MoveFromCorner(&mut self, server: &XServer, left: i32, top: i32) -> Result<(), Box<dyn Error>> {
        for look in 0_i32.._lookLimit {
            if look % _looksOfMove == 0_i32 {
                self.MoveBy(-_far, -_far)?;
                self.SendMark()?;
                self.MoveBy(left, top)?;
            }

            sleep(_lookPause);

            if server.PointerPlace()? == (left, top) {
                return Ok(());
            }
        }

        let place = server.PointerPlace()?;
        Err(format!("Mutter does not move the pointer to {left}, {top}. The X server has it at {place:?}.").into())
    }

    /// Moves the pointer by the distance, because the interface takes a place only on a recorded screen.
    fn MoveBy(&self, right: i32, down: i32) -> Result<(), GlibError> {
        let way = (f64::from(right), f64::from(down)).to_variant();
        self.Call(_session, "NotifyPointerMotionRelative", Some(&way))?;
        Ok(())
    }

    /// Calls the method of the present path and gives its answer.
    fn Call(&self, interface: &str, method: &str, values: Option<&Variant>) -> Result<Variant, GlibError> {
        self.CallAt((_interface, &self._path, interface), method, values)
    }

    /// Calls the method of the interface, which the program of the name has at the path, and gives its answer.
    fn CallAt(
        &self,
        (name, path, interface): (&str, &str, &str),
        method: &str,
        values: Option<&Variant>,
    ) -> Result<Variant, GlibError> {
        let flags = DBusCallFlags::NONE;
        self._bus.call_sync(
            Some(name),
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