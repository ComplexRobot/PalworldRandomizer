//! The steps of input that the driver asks for.

use std::io::{Error, ErrorKind, Result};
use std::time::Duration;

/// A step of input, with the numbers that the system gives its keys.
#[derive(Clone, Copy)]
pub(crate) enum InputStep {
    /// Moves the pointer to the point of the screen, from its left and its top. The systems other than macOS take whole
    /// pixels.
    Move(f64, f64),
    /// Presses the button, or releases it: 1 for the left, 2 for the middle and 3 for the right one.
    Button(u8, bool),
    /// Presses the key, or releases it.
    Key(u32, bool),
    /// Waits.
    Pause(Duration),
}

impl InputStep {
    /// Reads the steps, which spaces divide.
    pub(crate) fn ReadAll(text: &str) -> Result<Vec<Self>> {
        text.split_whitespace()
            .map(|step| {
                Self::Read(step).ok_or_else(|| Error::new(ErrorKind::InvalidInput, format!("No step is {step}.")))
            })
            .collect()
    }

    /// Reads a step: m and a place, d and u with a button that goes down and up, k and K with a key that does, or p
    /// with microseconds. Gives none for any other text.
    fn Read(text: &str) -> Option<Self> {
        let (letter, rest) = text.split_at_checked(1)?;

        match letter {
            "m" => {
                let (left, top) = rest.split_once(',')?;
                Some(Self::Move(left.parse().ok()?, top.parse().ok()?))
            }
            "d" | "u" => Some(Self::Button(rest.parse().ok()?, letter == "d")),
            "k" | "K" => Some(Self::Key(rest.parse().ok()?, letter == "k")),
            "p" => Some(Self::Pause(Duration::from_micros(rest.parse().ok()?))),
            _ => None,
        }
    }
}