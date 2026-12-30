//! The steps of input that the driver asks for.

use crate::MouseButton::MouseButton;
use crate::Order::ReadName;
use crate::Point::ReadPoint;
use std::error::Error;
use std::time::Duration;

/// A step of input, with the numbers that the system gives its keys.
#[derive(Clone, Copy)]
pub(crate) enum InputStep {
    /// Moves the pointer to the point of the screen, from its left and its top. The systems other than macOS take whole
    /// pixels.
    Move(f64, f64),
    /// Presses the button, or releases it.
    Button(MouseButton, bool),
    /// Presses the key, or releases it.
    Key(u32, bool),
    /// Waits.
    Pause(Duration),
}

impl InputStep {
    /// Reads the steps, which spaces divide.
    pub(crate) fn ReadAll(text: &str) -> Result<Vec<Self>, Box<dyn Error>> {
        text.split_whitespace()
            .map(|step| Self::Read(step).map_err(|failure| format!("The step {step} of the input: {failure}").into()))
            .collect()
    }

    /// Reads a step: m and a point, d and u with a button that goes down and up, k and K with a key that does, or p
    /// with microseconds.
    fn Read(text: &str) -> Result<Self, Box<dyn Error>> {
        let (letter, rest) = text.split_at_checked(1).ok_or("It starts with no letter.")?;

        match letter {
            "m" => ReadPoint(rest).map(|(left, top)| Self::Move(left, top)),
            "d" | "u" => Ok(Self::Button(ReadName(rest)?, letter == "d")),
            "k" | "K" => Ok(Self::Key(rest.parse()?, letter == "k")),
            "p" => Ok(Self::Pause(Duration::from_micros(rest.parse()?))),
            _ => Err("No step has this letter.".into()),
        }
    }
}