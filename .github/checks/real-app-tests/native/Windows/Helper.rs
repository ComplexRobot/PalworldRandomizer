//! The program beside the app. It also has a window from which the driver drags. The driver reaches the page by itself,
//! over the protocol of the browser. The program takes these orders:
//! - W with a process tells of the windows of the process from now on.
//! - I sends the steps of input.
//! - S answers once the threads of the app and its web view handled all input before it. It fails when that takes too
//!   long. The page can still have work to do.
//! - C with a path puts it into the open dialog for a file, and T with a name has that show the files of the type.
//! - Q gives what the open message says, and B with a label clicks its button.
//! - M minimizes the window, R brings it back, and F brings it to the front.
//! - P gives the processes that the app started, and K ends the app with them.
//! - Z with a process stops it, and Y lets it go on.
//! - O with a pattern opens the first file that it finds once that exists, so that no program can rename or remove the
//!   file, and gives its name. X closes the file.
//! - V with 1 or 0 turns the contrast theme of Windows on or off.
//! - G with a step sets the scale of the display, in steps from 100 percent, and gives the step before.
//! - H with points of the screen gives a line for each: the part of the window there and what `Describe` tells of that.
//!   N gives the kind of the window at one point, and U a line for each window that shows above that of the app.
//! - D with an offer of `DragOffer` shows the window of the drags, or hides it for the size 0.

use crate::Answer::{Answer, Nothing};
use crate::Clock::Repeat;
use crate::DragOffer::DragOffer;
use crate::Driver::Driver;
use crate::InputStep::InputStep;
use crate::Order::Order;
use crate::Windows::AppWindows::AppWindows;
use crate::Windows::DragSource::DragSource;
use crate::Windows::Process::Process;
use crate::Windows::Relative::{FamilyOf, Relative};
use crate::Windows::Window::{Ask, Describe, KindOf, WindowAt};
use crate::Windows::{Dialogs, Input, Machine};
use std::error::Error;
use std::fs::File;
use std::io::{Stdout, stdin, stdout};
use std::sync::Arc;
use std::thread;
use std::time::Duration;
use windows::Win32::UI::HiDpi::{DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2, SetProcessDpiAwarenessContext};
use windows::Win32::UI::WindowsAndMessaging::WM_NCHITTEST;

/// The time between two looks at the windows. No single event tells of each change.
const _lookPause: Duration = Duration::from_millis(4);

/// The longest wait for the text of a message.
const _textLimit: Duration = Duration::from_secs(1);

/// The most milliseconds of the wait for a window that tells its part at a point.
const _partWait: u32 = 1000;

/// The bits of half of a value that a message carries.
const _half: i32 = 0xFFFF;

/// The number of those bits.
const _halfBits: i32 = 16;

/// The app of the helper.
struct App {
    /// Its number.
    pub Number: u32,
    /// Its process, which stays open, so that no other one gets the number.
    pub Process: Process,
    /// Its windows.
    pub Windows: Arc<AppWindows>,
}

/// What the helper has at hand.
struct Helper {
    /// The connection to the driver.
    _driver: Arc<Driver<Stdout>>,
    /// The app, once the driver named it.
    _app: Option<App>,
    /// The window of the drags, once the driver asked for it.
    _source: Option<DragSource>,
    /// The file that no program can rename or remove.
    _heldFile: Option<File>,
}

/// Follows the orders of the driver until it ends.
pub fn Run() -> Result<(), Box<dyn Error>> {
    // SAFETY: The program has no window yet, whose scale the call could change.
    unsafe {
        SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)?;
    }

    Machine::ShowWindowsInDrags()?;
    let mut helper = Helper {
        _driver: Arc::new(Driver::New(stdout())),
        _app: None,
        _source: None,
        _heldFile: None,
    };
    let mut reader = stdin().lock();

    while let Some(order) = Order::Read(&mut reader)? {
        let answer = helper.Obey(&order);
        helper._driver.Answer(order.Number, answer);
    }

    Ok(())
}

impl Helper {
    /// Does what the order asks for.
    fn Obey(&mut self, order: &Order) -> Answer {
        let rest = order.Rest.as_str();

        match order.Letter {
            'W' => self.Watch(rest.parse()?)?,
            'I' => Input::Send(&InputStep::ReadAll(rest)?)?,
            'D' => self.ShowSource(rest)?,
            'O' => {
                let (file, name) = Machine::HoldFile(rest)?;
                self._heldFile = Some(file);
                return Ok(name);
            }
            'X' => self._heldFile = None,
            'V' => Machine::SetContrast(rest == "1")?,
            'G' => return Ok(Machine::SetScaleOfDisplay(rest.parse()?)?.to_string()),
            'Z' | 'Y' => Process::Hold(rest.parse()?, order.Letter == 'Z')?,
            'H' => return PartsAt(rest),
            'N' => return Ok(KindOf(WindowAt(PointOf(rest)?))),
            _ => return self.ObeyForApp(order.Letter, rest),
        }

        Ok(Nothing.to_owned())
    }

    /// Does what an order for the app asks for.
    fn ObeyForApp(&self, letter: char, rest: &str) -> Answer {
        let app = self._app.as_ref().ok_or("The driver named no app.")?;
        let windows = &app.Windows;

        match letter {
            'S' => windows.Settle()?,
            'C' => {
                let done = windows
                    .OpenDialog()
                    .and_then(|dialog| Dialogs::SelectFile(dialog, rest));
                windows.Look();
                done.ok_or("No dialog for a file is open.")?;
            }
            'T' => {
                let done = windows
                    .OpenDialog()
                    .and_then(|dialog| Dialogs::ChooseType(dialog, rest));
                done.ok_or("No open dialog offers this type of files.")?;
            }
            'B' => {
                let done = windows
                    .OpenDialog()
                    .and_then(|dialog| Dialogs::ClickButton(dialog, rest));
                done.ok_or("No message with this button is open.")?;
            }
            'Q' => {
                // A message that opens or closes at this moment gives an error for a part that is gone.
                let text = Repeat(_textLimit, || {
                    windows.OpenDialog().map(Dialogs::MessageText).transpose()
                })?;
                return Ok(text.unwrap_or_default());
            }
            'U' => return Ok(windows.Above()?),
            'M' => windows.Minimize()?,
            'R' => windows.Restore()?,
            'F' => windows.BringToFront()?,
            'P' => {
                let family = FamilyOf(app.Number, &app.Process)?;
                return Ok(family.iter().skip(1).map(Relative::Describe).collect());
            }
            // One of the processes can have ended by itself meanwhile.
            'K' => FamilyOf(app.Number, &app.Process)?.iter().for_each(|relative| {
                Process::End(relative.Number).unwrap_or_default();
            }),
            _ => return Err("The helper does not know this order.".into()),
        }

        Ok(Nothing.to_owned())
    }

    /// Tells the driver of the windows of the process from now on.
    fn Watch(&mut self, process: u32) -> Result<(), Box<dyn Error>> {
        let windows = Arc::new(AppWindows::New(process, Arc::clone(&self._driver)));
        let looking = Arc::clone(&windows);
        self._app = Some(App {
            Number: process,
            Process: Process::Open(process)?,
            Windows: windows,
        });
        thread::spawn(move || {
            loop {
                looking.Look();
                thread::sleep(_lookPause);
            }
        });
        Ok(())
    }

    /// Shows the window of the drags with the offer, or hides it.
    fn ShowSource(&mut self, offer: &str) -> Result<(), Box<dyn Error>> {
        let offer = DragOffer::Read(offer)?;
        let source = match self._source.take() {
            Some(source) => source,
            None => DragSource::Start(Arc::clone(&self._driver))?,
        };
        self._source.insert(source).Show(offer)
    }
}

/// The windows at the points, each on a line: the part there, by the code that the window gives to Windows, and what the
/// window is.
fn PartsAt(points: &str) -> Answer {
    points
        .split_whitespace()
        .map(|text| {
            let (left, top) = PointOf(text)?;
            let place = (top & _half) << _halfBits | (left & _half);
            let window = WindowAt((left, top));
            let part = Ask(window, WM_NCHITTEST, 0, place as isize, _partWait).unwrap_or_default() as i32;
            Ok(format!("{part}\t{}\n", Describe(window)))
        })
        .collect()
}

/// The point of the screen, as its left and its top with a comma between them.
fn PointOf(text: &str) -> Result<(i32, i32), Box<dyn Error>> {
    let (left, top) = text.split_once(',').ok_or("The order names no point.")?;
    Ok((left.parse()?, top.parse()?))
}