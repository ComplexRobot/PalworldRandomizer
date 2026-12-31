//! An event of `Input`, as the app or the window server takes it.

use objc2_core_foundation::CGPoint;
use objc2_core_graphics::{CGEvent, CGEventField};

/// The key F20, with which the app does nothing. Its release is a mark.
pub const MarkKey: u16 = 90;

/// An event of `Input`. The app gets several moves in a row as one, with the number of the first and the place of the
/// last.
#[derive(Clone, Copy)]
pub(super) struct TakenEvent {
    /// The number that `Input` gave it.
    pub Number: i64,
    /// Where the pointer was.
    pub Point: CGPoint,
    /// Whether it is a mark.
    pub IsMark: bool,
}

impl TakenEvent {
    /// Reads the event. Gives none for one that `Input` did not send.
    pub(super) fn Of(event: &CGEvent) -> Option<Self> {
        let key = CGEvent::integer_value_field(Some(event), CGEventField::KeyboardEventKeycode);
        let number = CGEvent::integer_value_field(Some(event), CGEventField::EventSourceUserData);
        (number > 0).then(|| Self {
            Number: number,
            Point: CGEvent::location(Some(event)),
            IsMark: key == i64::from(MarkKey),
        })
    }
}