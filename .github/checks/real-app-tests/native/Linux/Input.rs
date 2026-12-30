//! The mouse and the keyboard.

use crate::Clock;
use crate::InputStep::InputStep;
use crate::Linux::MutterPointer::MutterPointer;
use crate::Linux::WindowManager::WindowManager;
use crate::Linux::XServer::XServer;
use std::error::Error;
use std::sync::Arc;
use std::sync::atomic::AtomicBool;
use x11rb::connection::Connection as _;
use x11rb::protocol::xproto::{
    BUTTON_PRESS_EVENT, BUTTON_RELEASE_EVENT, ConnectionExt as _, KEY_PRESS_EVENT, KEY_RELEASE_EVENT, Keysym,
    MOTION_NOTIFY_EVENT,
};
use x11rb::protocol::xtest::ConnectionExt as _;
use x11rb::wrapper::ConnectionExt as _;

/// Sends input. The keys go through XTEST, which the X server handles as those of its own keyboard. So does the pointer
/// under xfwm4. Under Mutter, it goes through Mutter, which knows of no button that XTEST presses in Xwayland, and so
/// takes no drag of a window.
pub(super) struct Input {
    /// The connection to the X server.
    _server: XServer,
    /// What manages the windows.
    _manager: WindowManager,
    /// The pointer of Mutter, or none under another window manager.
    _mutter: Option<MutterPointer>,
    /// The code of the first key.
    _firstCode: u8,
    /// What each key gives, by its number of modifiers.
    _keys: Vec<Vec<Keysym>>,
}

impl Input {
    /// Connects to the X server, and to Mutter when it manages the windows. Lets no program hold up the input. The value
    /// tells the main thread whether a button of Mutter's pointer is down.
    pub(super) fn Open(isUnderMutter: bool, isButtonDown: Arc<AtomicBool>) -> Result<Self, Box<dyn Error>> {
        let server = XServer::Open()?;
        server.Connection.xtest_grab_control(true)?;
        // The keyboard that Mutter gets here can change the keys that the X server has.
        let mutter = isUnderMutter.then(|| MutterPointer::Open(isButtonDown)).transpose()?;
        let setup = server.Connection.setup();
        let (firstCode, count) = (setup.min_keycode, setup.max_keycode - setup.min_keycode + 1);
        let mapping = server.Connection.get_keyboard_mapping(firstCode, count)?.reply()?;
        let keys = mapping.keysyms.chunks(mapping.keysyms_per_keycode.into());
        Ok(Self {
            _keys: keys.map(<[Keysym]>::to_vec).collect(),
            _manager: WindowManager::New(&server)?,
            _mutter: mutter,
            _firstCode: firstCode,
            _server: server,
        })
    }

    /// Returns once the window manager handled all input before this call and moved a dragged window, and the X server
    /// has what the window manager sent it then. Gives an error when that takes too long.
    pub(super) fn Settle(&mut self) -> Result<(), Box<dyn Error>> {
        let isMoving = self._mutter.as_mut().map_or(Ok(false), MutterPointer::Meet)?;
        self._manager.Meet(&self._server)?;

        if isMoving {
            self._manager.WaitForRest(&self._server)?;
        }

        self._server.Connection.sync()?;
        Ok(())
    }

    /// Sends the steps, one right after the other, and returns once the X server took the keys, and Mutter a release of
    /// its pointer. Mutter handles a move with a pressed button later.
    pub(super) fn Send(&mut self, steps: &[InputStep]) -> Result<(), Box<dyn Error>> {
        for &step in steps {
            match step {
                InputStep::Move(left, top) => self.Move(left as i32, top as i32)?,
                InputStep::Button(button, isDown) => self.Press(button, isDown)?,
                InputStep::Key(key, isDown) => {
                    let event = if isDown { KEY_PRESS_EVENT } else { KEY_RELEASE_EVENT };
                    self.Fake(event, self.CodeOf(key)?, (0, 0))?;
                }
                InputStep::Pause(time) => {
                    self._server.Connection.flush()?;
                    Clock::Wait(time);
                }
            }
        }

        if let Some(pointer) = self._mutter.as_mut().filter(|pointer| pointer.IsReleasing()) {
            pointer.Meet()?;
        }

        self._server.Connection.sync()?;
        Ok(())
    }

    /// Moves the pointer to the point of the screen.
    fn Move(&mut self, left: i32, top: i32) -> Result<(), Box<dyn Error>> {
        match &mut self._mutter {
            Some(pointer) => pointer.Move(&self._server, left, top),
            None => self.Fake(MOTION_NOTIFY_EVENT, 0, (left.try_into()?, top.try_into()?)),
        }
    }

    /// Presses the button, or releases it.
    fn Press(&mut self, button: u8, isDown: bool) -> Result<(), Box<dyn Error>> {
        if isDown {
            // A press that comes while xfwm4 still handles the last one gets lost.
            self._manager.Meet(&self._server)?;
        }

        if let Some(pointer) = &mut self._mutter {
            return Ok(pointer.Press(button, isDown)?);
        }

        self.Fake(
            if isDown {
                BUTTON_PRESS_EVENT
            } else {
                BUTTON_RELEASE_EVENT
            },
            button,
            (0, 0),
        )
    }

    /// Sends the event with its button or key, or with its place.
    fn Fake(&self, event: u8, detail: u8, (left, top): (i16, i16)) -> Result<(), Box<dyn Error>> {
        self._server
            .Connection
            .xtest_fake_input(event, detail, 0, self._server.Root, left, top, 0)?;
        Ok(())
    }

    /// The code of the key that gives the letter with the fewest modifiers.
    fn CodeOf(&self, letter: Keysym) -> Result<u8, Box<dyn Error>> {
        let places = self._keys.iter().enumerate();
        let found = places.filter_map(|(key, letters)| Some((letters.iter().position(|&own| own == letter)?, key)));
        let (_, key) = found
            .min()
            .ok_or_else(|| format!("No key gives the letter {letter:#x}."))?;
        Ok(self._firstCode + u8::try_from(key)?)
    }
}