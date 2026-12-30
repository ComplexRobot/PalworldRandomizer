//! The mouse and the keyboard.

use crate::Clock;
use crate::InputStep::InputStep;
use objc2_core_foundation::{CFRetained, CGPoint};
use objc2_core_graphics::{
    CGEvent, CGEventField, CGEventFlags, CGEventSource, CGEventSourceStateID, CGEventTapLocation, CGEventType,
    CGMouseButton,
};

/// A button of the mouse, with the events that it makes.
#[derive(Clone, Copy)]
struct MouseButton {
    /// The button.
    pub Button: CGMouseButton,
    /// The event of its press.
    pub Down: CGEventType,
    /// The event of its release.
    pub Up: CGEventType,
    /// The event of a move while it is down.
    pub Dragged: CGEventType,
}

/// The left button.
const _left: MouseButton = MouseButton {
    Button: CGMouseButton::Left,
    Down: CGEventType::LeftMouseDown,
    Up: CGEventType::LeftMouseUp,
    Dragged: CGEventType::LeftMouseDragged,
};

/// The middle button.
const _middle: MouseButton = MouseButton {
    Button: CGMouseButton::Center,
    Down: CGEventType::OtherMouseDown,
    Up: CGEventType::OtherMouseUp,
    Dragged: CGEventType::OtherMouseDragged,
};

/// The right button.
const _right: MouseButton = MouseButton {
    Button: CGMouseButton::Right,
    Down: CGEventType::RightMouseDown,
    Up: CGEventType::RightMouseUp,
    Dragged: CGEventType::RightMouseDragged,
};

/// Sends input where that of a mouse and a keyboard enters the system.
pub(super) struct Input {
    /// The source of the events.
    _source: Option<CFRetained<CGEventSource>>,
    /// Where the pointer is.
    _point: CGPoint,
    /// The button that is down.
    _held: Option<MouseButton>,
    /// The modifiers that are down, which each event tells too.
    _modifiers: CGEventFlags,
}

impl Input {
    /// Makes the source. The system would leave out the input of a real mouse for a moment after each event.
    pub(super) fn New() -> Self {
        let source = CGEventSource::new(CGEventSourceStateID::HIDSystemState);
        CGEventSource::set_local_events_suppression_interval(source.as_deref(), 0.0);
        Self {
            _source: source,
            _point: CGPoint::ZERO,
            _held: None,
            _modifiers: CGEventFlags::empty(),
        }
    }

    /// Sends the steps, and returns once the system took the last one.
    pub(super) fn Send(&mut self, steps: &[InputStep]) {
        for &step in steps {
            let event = match step {
                InputStep::Move(left, top) => self.Move(left, top),
                InputStep::Button(number, isDown) => self.PressButton(number, isDown),
                InputStep::Key(key, isDown) => self.PressKey(key, isDown),
                InputStep::Pause(time) => {
                    Clock::Wait(time);
                    None
                }
            };

            if let Some(event) = event {
                CGEvent::set_flags(Some(&event), self._modifiers);
                CGEvent::post(CGEventTapLocation::HIDEventTap, Some(&event));
            }
        }
    }

    /// The event that moves the pointer to the point of the screen, which drags while a button is down.
    fn Move(&mut self, left: f64, top: f64) -> Option<CFRetained<CGEvent>> {
        self._point = CGPoint::new(left, top);
        let kind = self._held.map_or(CGEventType::MouseMoved, |button| button.Dragged);
        self.MouseEvent(kind, self._held.unwrap_or(_left))
    }

    /// The event that presses the button of the number, or releases it.
    fn PressButton(&mut self, number: u8, isDown: bool) -> Option<CFRetained<CGEvent>> {
        let button = match number {
            1 => _left,
            2 => _middle,
            _ => _right,
        };
        self._held = isDown.then_some(button);
        let event = self.MouseEvent(if isDown { button.Down } else { button.Up }, button);
        CGEvent::set_integer_value_field(event.as_deref(), CGEventField::MouseEventClickState, 1);
        event
    }

    /// The event that presses the key of the code, or releases it.
    fn PressKey(&mut self, code: u32, isDown: bool) -> Option<CFRetained<CGEvent>> {
        self._modifiers.set(ModifierOf(code), isDown);
        CGEvent::new_keyboard_event(self._source.as_deref(), code as u16, isDown)
    }

    /// An event of the mouse where the pointer is.
    fn MouseEvent(&self, kind: CGEventType, button: MouseButton) -> Option<CFRetained<CGEvent>> {
        CGEvent::new_mouse_event(self._source.as_deref(), kind, self._point, button.Button)
    }
}

/// The modifier that the key of the code is, or an empty one for any other key.
fn ModifierOf(code: u32) -> CGEventFlags {
    match code {
        55 => CGEventFlags::MaskCommand,
        56 => CGEventFlags::MaskShift,
        58 => CGEventFlags::MaskAlternate,
        59 => CGEventFlags::MaskControl,
        _ => CGEventFlags::empty(),
    }
}