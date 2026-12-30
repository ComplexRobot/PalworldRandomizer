//! The program that manages the windows.

use crate::Linux::XServer::XServer;
use std::error::Error;
use std::thread::sleep;
use std::time::{Duration, Instant};
use x11rb::connection::Connection as _;
use x11rb::protocol::Event;
use x11rb::protocol::xproto::{ClientMessageEvent, ConnectionExt as _, CreateWindowAux, EventMask};

/// The longest wait for the answer of the window manager.
const _answerLimit: Duration = Duration::from_secs(1);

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
    /// Whether the window manager answered so far. No screen without one gets an answer.
    _isAnswering: bool,
}

impl WindowManager {
    /// Makes the window for the requests.
    pub(super) fn New(server: &XServer) -> Result<Self, Box<dyn Error>> {
        let settings = CreateWindowAux::new().event_mask(EventMask::PROPERTY_CHANGE);
        Ok(Self {
            _asking: server.HiddenWindow(&settings)?,
            _request: server.Atom("_NET_REQUEST_FRAME_EXTENTS")?,
            _answer: server.Atom("_NET_FRAME_EXTENTS")?,
            _isAnswering: true,
        })
    }

    /// Returns once the window manager handled every event before this call. A press that comes while xfwm4 still
    /// handles the last one gets lost.
    pub(super) fn Meet(&mut self, server: &XServer) -> Result<(), Box<dyn Error>> {
        if !self._isAnswering {
            return Ok(());
        }

        let request = ClientMessageEvent::new(_valueBits, self._asking, self._request, [0; 5]);
        let mask = EventMask::SUBSTRUCTURE_NOTIFY | EventMask::SUBSTRUCTURE_REDIRECT;
        server.Connection.send_event(false, server.Root, mask, request)?;
        server.Connection.flush()?;
        let end = Instant::now() + _answerLimit;

        while Instant::now() < end {
            match server.Connection.poll_for_event()? {
                Some(Event::PropertyNotify(change)) if change.atom == self._answer => return Ok(()),
                Some(_) => (),
                None => sleep(_lookPause),
            }
        }

        self._isAnswering = false;
        eprintln!("The window manager does not answer the probe.");
        Ok(())
    }
}