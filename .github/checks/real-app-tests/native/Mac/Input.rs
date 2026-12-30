//! The mouse and the keyboard.

use crate::Clock;
use crate::InputStep::InputStep;
use crate::MouseButton::MouseButton;
use objc2_core_foundation::{CFRetained, CGPoint};
use objc2_core_graphics::{
    CGEvent, CGEventField, CGEventFlags, CGEventSource, CGEventSourceStateID, CGEventTapLocation, CGEventType,
    CGMouseButton,
};
use std::error::Error;
use std::time::{Duration, Instant};

/// The longest time between two presses of a double click, as macOS has it unless the user changes it.
const _doubleClickLimit: Duration = Duration::from_millis(500);

/// The most points between two presses of a double click.
const _doubleClickReach: f64 = 4.0;

/// A press of the button, for the count of the clicks at one place.
struct Press {
    /// When it came.
    pub Time: Instant,
    /// Where it was.
    pub Point: CGPoint,
    /// Which click at the place it is.
    pub Count: i64,
}

/// The key Command.
const _command: u32 = 55;

/// The key Shift.
const _shift: u32 = 56;

/// The key Option.
const _option: u32 = 58;

/// The key Control.
const _control: u32 = 59;

/// A key that no keyboard of a Mac has and no program knows. Its release marks a place among the input.
const _markKey: u16 = 90;

/// Sends input where that of a mouse and a keyboard enters the system.
pub(super) struct Input {
    /// The source of the events.
    _source: Option<CFRetained<CGEventSource>>,
    /// Where the pointer is.
    _point: CGPoint,
    /// Whether the button is down.
    _isHeld: bool,
    /// The last press.
    _lastPress: Option<Press>,
    /// The modifiers that are down, which each event tells too.
    _modifiers: CGEventFlags,
    /// Whether input went out that the app may not have taken yet.
    _isOpen: bool,
    /// Whether the pointer moved with the pressed button and `TakeDrag` did not tell that after the release yet.
    _isDrag: bool,
    /// The number of the last mark.
    _mark: i64,
}

impl Input {
    /// Makes the source. The system would leave out the input of a real mouse for a moment after each event.
    pub(super) fn New() -> Self {
        let source = CGEventSource::new(CGEventSourceStateID::HIDSystemState);
        CGEventSource::set_local_events_suppression_interval(source.as_deref(), 0.0);
        Self {
            _source: source,
            _point: CGPoint::ZERO,
            _isHeld: false,
            _lastPress: None,
            _modifiers: CGEventFlags::empty(),
            _isOpen: false,
            _isDrag: false,
            _mark: 0,
        }
    }

    /// Sends the steps, and returns once the system took the last one.
    pub(super) fn Send(&mut self, steps: &[InputStep]) -> Result<(), Box<dyn Error>> {
        steps.iter().try_for_each(|&step| self.Do(step))
    }

    /// Does the step.
    fn Do(&mut self, step: InputStep) -> Result<(), Box<dyn Error>> {
        let event = match step {
            InputStep::Move(left, top) => self.Move(left, top),
            InputStep::Button(button, isDown) => self.PressButton(button, isDown),
            InputStep::Key(key, isDown) => self.PressKey(key, isDown),
            InputStep::Pause(time) => {
                Clock::Wait(time);
                return Ok(());
            }
        };
        self._isOpen = true;
        self.Post(&*event.ok_or("The system makes no event for the input.")?);
        Ok(())
    }

    /// Whether the app may still have to take some of the input.
    pub(super) fn IsOpen(&self) -> bool {
        self._isOpen
    }

    /// Notes that the app took all input.
    pub(super) fn Close(&mut self) {
        self._isOpen = false;
    }

    /// Sends a mark the same way as the input, and gives its number, which is greater than those before.
    pub(super) fn Mark(&mut self) -> Result<i64, Box<dyn Error>> {
        let event = CGEvent::new_keyboard_event(self._source.as_deref(), _markKey, false);
        let event = event.ok_or("The system makes no event for a mark.")?;
        self._mark += 1;
        CGEvent::set_integer_value_field(Some(&event), CGEventField::EventSourceUserData, self._mark);
        self.Post(&event);
        Ok(self._mark)
    }

    /// The number of the mark that the event is, or none for any other event.
    pub(super) fn MarkOf(event: &CGEvent) -> Option<i64> {
        let key = CGEvent::integer_value_field(Some(event), CGEventField::KeyboardEventKeycode);
        let mark = CGEvent::integer_value_field(Some(event), CGEventField::EventSourceUserData);
        (key == i64::from(_markKey) && mark > 0).then_some(mark)
    }

    /// Whether the button is down.
    pub(super) fn IsHeld(&self) -> bool {
        self._isHeld
    }

    /// Whether the pointer can have moved a window since the last call that came after a release.
    pub(super) fn TakeDrag(&mut self) -> bool {
        let isDrag = self._isDrag;
        self._isDrag &= self._isHeld;
        isDrag
    }

    /// Sends the event where that of a real device enters the system.
    fn Post(&self, event: &CGEvent) {
        CGEvent::set_flags(Some(event), self._modifiers);
        CGEvent::post(CGEventTapLocation::HIDEventTap, Some(event));
    }

    /// The event that moves the pointer to the point of the screen, which drags while the button is down.
    fn Move(&mut self, left: f64, top: f64) -> Option<CFRetained<CGEvent>> {
        self._point = CGPoint::new(left, top);
        self._isDrag |= self._isHeld;
        self.MouseEvent(if self._isHeld {
            CGEventType::LeftMouseDragged
        } else {
            CGEventType::MouseMoved
        })
    }

    /// The event that presses the button, or releases it.
    fn PressButton(&mut self, MouseButton::Left: MouseButton, isDown: bool) -> Option<CFRetained<CGEvent>> {
        self._isHeld = isDown;

        if isDown {
            self.CountPress();
        }

        let count = self._lastPress.as_ref().map_or(1, |press| press.Count);
        let event = self.MouseEvent(if isDown {
            CGEventType::LeftMouseDown
        } else {
            CGEventType::LeftMouseUp
        });
        CGEvent::set_integer_value_field(event.as_deref(), CGEventField::MouseEventClickState, count);
        event
    }

    /// Counts a press as a further click when the last one was near in place and time, as macOS does for a real mouse.
    /// The system leaves the count of an event that a program makes as it is.
    fn CountPress(&mut self) {
        let (now, point) = (Instant::now(), self._point);
        let last = self._lastPress.take().filter(|last| {
            now - last.Time < _doubleClickLimit
                && (last.Point.x - point.x).abs() <= _doubleClickReach
                && (last.Point.y - point.y).abs() <= _doubleClickReach
        });
        self._lastPress = Some(Press {
            Time: now,
            Point: point,
            Count: last.map_or(1, |last| last.Count + 1),
        });
    }

    /// The event that presses the key of the code, or releases it.
    fn PressKey(&mut self, code: u32, isDown: bool) -> Option<CFRetained<CGEvent>> {
        self._modifiers.set(ModifierOf(code), isDown);
        CGEvent::new_keyboard_event(self._source.as_deref(), code as u16, isDown)
    }

    /// An event of the mouse where the pointer is.
    fn MouseEvent(&self, kind: CGEventType) -> Option<CFRetained<CGEvent>> {
        CGEvent::new_mouse_event(self._source.as_deref(), kind, self._point, CGMouseButton::Left)
    }
}

/// The modifier that the key of the code is, or an empty one for any other key.
fn ModifierOf(code: u32) -> CGEventFlags {
    match code {
        _command => CGEventFlags::MaskCommand,
        _shift => CGEventFlags::MaskShift,
        _option => CGEventFlags::MaskAlternate,
        _control => CGEventFlags::MaskControl,
        _ => CGEventFlags::empty(),
    }
}