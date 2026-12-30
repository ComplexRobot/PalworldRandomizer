//! The program that manages the windows.

use crate::Linux::XServer::XServer;
use crate::Probing;
use std::error::Error;
use std::thread::sleep;
use std::time::{Duration, Instant};
use x11rb::NONE;
use x11rb::connection::Connection as _;
use x11rb::protocol::Event;
use x11rb::protocol::xproto::{ClientMessageEvent, ConnectionExt as _, CreateWindowAux, EventMask};

/// The longest wait for the answer of the window manager.
const _answerLimit: Duration = Duration::from_secs(5);

/// The time between two looks for its answer.
const _lookPause: Duration = Duration::from_micros(50);

/// The size of a value in a message.
const _valueBits: u8 = 32;

/// Asks the window manager. It answers each request for the size of a frame, also for a window that never shows.
pub(super) struct WindowManager {
    /// The window for which this asks.
    _asking: u32,
    /// The request.
    _request: u32,
    /// The property that takes the answer.
    _answer: u32,
    /// The selection that belongs to the window manager of the screen.
    _ownership: u32,
    /// The property with the window in front.
    _active: u32,
    /// The number of requests without an answer so far.
    _openCount: u32,
}

impl WindowManager {
    /// Makes the window for the requests.
    pub(super) fn New(server: &XServer) -> Result<Self, Box<dyn Error>> {
        let settings = CreateWindowAux::new().event_mask(EventMask::PROPERTY_CHANGE);
        Ok(Self {
            _asking: server.HiddenWindow(&settings)?,
            _request: server.Atom("_NET_REQUEST_FRAME_EXTENTS")?,
            _answer: server.Atom("_NET_FRAME_EXTENTS")?,
            _ownership: server.Atom("WM_S0")?,
            _active: server.Atom("_NET_ACTIVE_WINDOW")?,
            _openCount: 0,
        })
    }

    /// Returns once the window manager handled every event before this call, and at once on a screen without one.
    /// Gives an error when it does not answer in time. The answer of an earlier request counts for that one alone.
    pub(super) fn Meet(&mut self, server: &XServer) -> Result<(), Box<dyn Error>> {
        if server.Connection.get_selection_owner(self._ownership)?.reply()?.owner == NONE {
            return Ok(());
        }

        let request = ClientMessageEvent::new(_valueBits, self._asking, self._request, [0; 5]);
        let mask = EventMask::SUBSTRUCTURE_NOTIFY | EventMask::SUBSTRUCTURE_REDIRECT;
        server.Connection.send_event(false, server.Root, mask, request)?;
        server.Connection.flush()?;
        self._openCount += 1;
        let end = Instant::now() + _answerLimit;

        while self._openCount > 0 {
            match server.Connection.poll_for_event()? {
                Some(Event::PropertyNotify(change)) if change.atom == self._answer => self._openCount -= 1,
                Some(_) => (),
                None if Instant::now() > end => {
                    return Err(format!("The window manager did not answer within {_answerLimit:?}.").into());
                }
                None => sleep(_lookPause),
            }
        }

        Ok(())
    }

    /// Returns once the window in front rests. The window that a pointer drags is the one in front.
    pub(super) fn WaitForRest(&self, server: &XServer) -> Result<(), Box<dyn Error>> {
        Probing::WaitForRest(|| {
            let active = server.Property(server.Root, self._active)?;
            Ok(active.first().map(|&window| server.PlaceOf(window)).transpose()?)
        })
    }
}