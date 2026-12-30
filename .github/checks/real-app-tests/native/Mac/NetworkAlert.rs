//! The alert in which macOS asks whether a program may find devices on local networks. It lies over every other window
//! and shows on some new machines of GitHub.

use crate::Mac::Control::Control;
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
/// without an alert.
pub fn Refuse(process: i32) -> Result<(), Box<dyn Error>> {
    let program = Control::OfProcess(process);
    let start = Instant::now();

    while let Some(alert) = FindAlert(&program) {
        if start.elapsed() > _limit {
            return Err("The alert about local networks stays on the screen.".into());
        }

        let button = alert
            .Parts("AXChildren")
            .into_iter()
            .find(|part| part.IsOfRole("AXButton") && part.Text("AXTitle").as_deref() == Some(_refusal));
        button
            .ok_or("The alert about local networks has no button that refuses.")?
            .Press()?;
        println!("Refused an alert about local networks.");
        sleep(_lookPause);
    }

    Ok(())
}

/// The first window of the program that holds the text of the alert.
fn FindAlert(program: &Control) -> Option<Control> {
    program.Parts("AXWindows").into_iter().find(|window| {
        let parts = window.Parts("AXChildren");
        let texts = parts.iter().filter_map(|part| part.Text("AXValue"));
        texts.into_iter().any(|text| text.contains(_alertText))
    })
}