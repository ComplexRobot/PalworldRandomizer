//! The alert in which macOS asks whether a program may find devices on local networks. It lies over every other window
//! and shows on some new machines of GitHub.

use crate::Mac::Control::Control;
use objc2_app_kit::NSRunningApplication;
use std::error::Error;
use std::thread::sleep;
use std::time::{Duration, Instant};

/// A part of the text of the alert.
const _alertText: &str = "find devices on local networks";

/// The title of the button that refuses.
const _refusal: &str = "Don\u{2019}t Allow";

/// The time in which each alert has to be gone.
const _limit: Duration = Duration::from_secs(10);

/// The time between two looks at the alerts.
const _lookPause: Duration = Duration::from_millis(100);

/// Presses Don't Allow on each such alert of the process that shows the alerts of macOS, until none is left. Passes
/// without an alert, and when the process ended, which it does after its last alert at times. Fails when a process that
/// runs does not tell in time whether an alert shows.
pub fn Refuse(process: i32) -> Result<(), Box<dyn Error>> {
    let program = Control::OfProcess(process);
    let start = Instant::now();

    loop {
        let reason = match RefuseOne(&program) {
            Ok(false) => return Ok(()),
            // AppKit knows this process as long as it runs.
            Err(failure) if NSRunningApplication::runningApplicationWithProcessIdentifier(process).is_none() => {
                println!("No alert is left, because the process {process} of the alerts ended. {failure}");
                return Ok(());
            }
            Ok(true) => "The alert about local networks stays on the screen.".into(),
            Err(failure) => failure,
        };

        if start.elapsed() > _limit {
            return Err(reason);
        }

        sleep(_lookPause);
    }
}

/// Presses the button of the first alert. Gives whether there was one.
fn RefuseOne(program: &Control) -> Result<bool, Box<dyn Error>> {
    let alert = program.FindIn("AXWindows", |window| Ok(IsAlert(&window)?.then_some(window)))?;
    let Some(alert) = alert else {
        return Ok(false);
    };
    let button = alert.FindPart(|part| {
        let isRefusal = part.IsOfRole("AXButton")? && part.Text("AXTitle")?.as_deref() == Some(_refusal);
        Ok(isRefusal.then_some(part))
    })?;
    button
        .ok_or("The alert about local networks has no button that refuses.")?
        .Press()?;
    println!("Refused an alert about local networks.");
    Ok(true)
}

/// Whether the window holds the text of the alert.
fn IsAlert(window: &Control) -> Result<bool, Box<dyn Error>> {
    let text = window.FindPart(|part| Ok(part.Value()?.filter(|text| text.contains(_alertText))))?;
    Ok(text.is_some())
}