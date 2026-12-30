//! The program beside Safari, which sends input, places the window and watches the dialog for a file, because no page
//! can do that. It takes these orders and tells each change of the watched dialog, or null for none:
//! - I sends the steps of input.
//! - W with a left, a top, a width and a height places the window in front.
//! - D with 1 watches the dialog from now on, and with 0 no longer.

use crate::Answer::Nothing;
use crate::Clock::Repeat;
use crate::Driver::Driver;
use crate::InputStep::InputStep;
use crate::LastTold::LastTold;
use crate::Mac::Control::Control;
use crate::Mac::Input::Input;
use crate::Mac::SafariDialog::SafariDialog;
use crate::Order::Order;
use objc2_application_services::{AXValue, AXValueType};
use objc2_core_foundation::{CGPoint, CGSize};
use std::error::Error;
use std::io::{Write, stdin, stdout};
use std::ptr::NonNull;
use std::sync::{Arc, Mutex, PoisonError};
use std::thread::{sleep, spawn};
use std::time::Duration;

/// The longest wait for a window of Safari, which has none for a moment after its start.
const _windowLimit: Duration = Duration::from_secs(10);

/// The time between two looks at the dialog. The system tells no event when it takes a file or its button wakes up.
const _lookPause: Duration = Duration::from_millis(10);

/// Follows the orders of the driver for the Safari of the process until the driver ends.
pub fn Run(process: i32) -> Result<(), Box<dyn Error>> {
    let driver = Arc::new(Driver::New(stdout()));
    let isWatched = Arc::new(Mutex::new(false));
    let (watching, telling) = (Arc::clone(&isWatched), Arc::clone(&driver));
    spawn(move || Watch(process, &watching, &telling));
    let safari = Control::OfProcess(process);
    let mut input = Input::New();
    let mut reader = stdin().lock();

    while let Some(order) = Order::Read(&mut reader)? {
        let done = match order.Letter {
            'I' => InputStep::ReadAll(&order.Rest)
                .map(|steps| input.Send(&steps))
                .map_err(Into::into),
            'W' => Place(&safari, &order.Rest),
            'D' => {
                *isWatched.lock().unwrap_or_else(PoisonError::into_inner) = order.Rest == "1";
                Ok(())
            }
            _ => Err("The program beside Safari does not know this order.".into()),
        };
        driver.Answer(order.Number, done.map(|()| Nothing.to_owned()));
    }

    Ok(())
}

/// The window of Safari in front.
fn FrontWindow(safari: &Control) -> Result<Control, Box<dyn Error>> {
    let window = safari.Part("AXFocusedWindow")?;
    Ok(window.ok_or("Safari has no window in front.")?)
}

/// Gives the window in front the place once Safari has one, as its left, top, width and height with a space between them.
fn Place(safari: &Control, place: &str) -> Result<(), Box<dyn Error>> {
    let numbers = place.split(' ').map(str::parse).collect::<Result<Vec<f64>, _>>()?;
    let &[left, top, width, height] = numbers.as_slice() else {
        return Err("The place of a window has four numbers.".into());
    };
    let window = Repeat(_windowLimit, || FrontWindow(safari))?;
    let mut corner = CGPoint::new(left, top);
    let mut size = CGSize::new(width, height);

    // SAFETY: Each value has the type that the call names, and lives during the call.
    let (corner, size) = unsafe {
        (
            AXValue::new(AXValueType::CGPoint, NonNull::from(&mut corner).cast()),
            AXValue::new(AXValueType::CGSize, NonNull::from(&mut size).cast()),
        )
    };

    let (corner, size) = corner.zip(size).ok_or("The system takes no place for a window.")?;
    window.Write("AXPosition", &corner)?;
    window.Write("AXSize", &size)?;
    Ok(())
}

/// Tells the driver each change of the dialog while it is watched. No look goes on once the watch has ended. A look at
/// which Safari does not answer tells nothing.
fn Watch(process: i32, isWatched: &Mutex<bool>, driver: &Driver<impl Write>) {
    let safari = Control::OfProcess(process);
    let mut told = LastTold::New("Dialog");
    let mut button = None;
    let mut lastFailure = None;

    loop {
        let watched = isWatched.lock().unwrap_or_else(PoisonError::into_inner);

        if *watched {
            let dialog = Describe(&safari, &mut button).map(|dialog| told.Tell(driver, dialog));
            Report(dialog.err().map(|failure| failure.to_string()), &mut lastFailure);
        }

        drop(watched);
        sleep(_lookPause);
    }
}

/// Writes the failure of a look into the log, unless the look before had the same one.
fn Report(failure: Option<String>, last: &mut Option<String>) {
    if let Some(failure) = failure.as_ref().filter(|_| failure != *last) {
        eprintln!("The program beside Safari cannot see its dialog: {failure}");
    }

    *last = failure;
}

/// What the dialog over the window shows, or none. The box for a path is a sheet over the sheet of the dialog. The
/// button stays the same while the dialog is open, and looking for it takes long.
fn Describe(safari: &Control, known: &mut Option<Control>) -> Result<Option<SafariDialog>, Box<dyn Error>> {
    // A look that fails looks for the button again.
    let button = known.take();
    let sheet = match safari.Part("AXFocusedWindow")? {
        Some(window) if window.IsOfRole("AXSheet")? => window,
        _ => return Ok(None),
    };
    let isOverSheet = match sheet.Part("AXParent")? {
        Some(parent) => parent.IsOfRole("AXSheet")?,
        None => false,
    };

    if isOverSheet {
        return Ok(Some(SafariDialog {
            HasPathBox: true,
            ..SafariDialog::default()
        }));
    }

    let button = button.map_or_else(|| TakingButton(&sheet), |button| Ok(Some(button)))?;
    let isReady = button.as_ref().map_or(Ok(false), |button| button.IsTrue("AXEnabled"))?;
    let file = ChosenFile(safari)?;
    *known = button;
    Ok(Some(SafariDialog {
        HasPathBox: false,
        IsReady: isReady,
        File: file,
    }))
}

/// The button of the dialog that takes the file, which can lie in a group of the dialog.
fn TakingButton(dialog: &Control) -> Result<Option<Control>, Box<dyn Error>> {
    dialog.FindIn("AXChildren", |part| {
        if part.Text("AXIdentifier")?.as_deref() == Some("OKButton") {
            return Ok(Some(part));
        }

        if part.IsOfRole("AXSplitGroup")? {
            return TakingButton(&part);
        }

        Ok(None)
    })
}

/// The name of the file that is chosen in the list with the keys. A part of the chosen entry holds the name.
fn ChosenFile(safari: &Control) -> Result<Option<String>, Box<dyn Error>> {
    let Some(list) = safari.Part("AXFocusedUIElement")? else {
        return Ok(None);
    };
    let Some(entry) = list.Parts("AXSelectedChildren")?.into_iter().next() else {
        return Ok(None);
    };
    entry.FindIn("AXChildren", |part| {
        Ok(part.Text("AXValue")?.filter(|name| name.contains('.')))
    })
}