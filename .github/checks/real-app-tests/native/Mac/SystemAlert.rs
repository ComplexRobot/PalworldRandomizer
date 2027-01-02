//! The alerts that a process of macOS shows over every other window: the messages of an app, and the question whether a
//! program may find devices on local networks, which comes on some new machines of GitHub.

use crate::Mac::Control::Control;
use objc2_app_kit::NSRunningApplication;
use std::error::Error;
use std::thread::sleep;
use std::time::{Duration, Instant};

/// A part of the text of the alert about local networks.
const _networkText: &str = "find devices on local networks";

/// The title of its button that refuses.
const _refusal: &str = "Don\u{2019}t Allow";

/// The time in which each alert has to be gone.
const _limit: Duration = Duration::from_secs(10);

/// The time between two looks at the alerts.
const _lookPause: Duration = Duration::from_millis(100);

/// Presses Don't Allow on each alert about local networks, as `Press` does.
pub fn Refuse(process: i32) -> Result<(), Box<dyn Error>> {
    Press(process, _networkText, _refusal)
}

/// Presses the button of the title on each alert with the text of the process that shows the alerts of macOS, until
/// none is left, and prints a line for each press. Passes without an alert, and when the process ended, which it does
/// after its last alert at times. Fails when a process that runs does not tell in time whether an alert shows,
/// when an alert has no such button, and when one is still there after the limit.
pub fn Press(process: i32, text: &str, title: &str) -> Result<(), Box<dyn Error>> {
    let program = Control::OfProcess(process);
    let start = Instant::now();

    loop {
        let reason = match PressOne(&program, text, title) {
            Ok(false) => return Ok(()),
            // AppKit knows this process as long as it runs.
            Err(failure) if NSRunningApplication::runningApplicationWithProcessIdentifier(process).is_none() => {
                println!("No alert is left, because the process {process} of the alerts ended. {failure}");
                return Ok(());
            }
            Ok(true) => format!("The alert \"{text}\" stays on the screen.").into(),
            Err(failure) => failure,
        };

        if start.elapsed() > _limit {
            return Err(reason);
        }

        sleep(_lookPause);
    }
}

/// Presses the button of the first alert with the text. Gives whether there was one.
fn PressOne(program: &Control, text: &str, title: &str) -> Result<bool, Box<dyn Error>> {
    let alert = program.FindIn("AXWindows", |window| Ok(HasText(&window, text)?.then_some(window)))?;
    let Some(alert) = alert else {
        return Ok(false);
    };
    let button = alert.FindPart(|part| {
        let isWanted = part.IsOfRole("AXButton")? && part.Text("AXTitle")?.as_deref() == Some(title);
        Ok(isWanted.then_some(part))
    })?;
    button
        .ok_or_else(|| format!("The alert \"{text}\" has no button \"{title}\"."))?
        .Press()?;
    println!("Pressed \"{title}\" on the alert \"{text}\".");
    Ok(true)
}

/// Whether the window shows the text.
fn HasText(window: &Control, text: &str) -> Result<bool, Box<dyn Error>> {
    let shown = window.FindPart(|part| Ok(part.Value()?.filter(|shown| shown.contains(text))))?;
    Ok(shown.is_some())
}