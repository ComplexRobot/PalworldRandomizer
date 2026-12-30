//! The accessibility interface of macOS, which knows the controls of every program.

use objc2_application_services::{AXError, AXUIElement};
use objc2_core_foundation::{CFArray, CFBoolean, CFRetained, CFString, CFType, ConcreteType};
use std::error::Error;
use std::ptr::{NonNull, null};

/// A control, a window or a program.
#[derive(Clone)]
pub(super) struct Control {
    /// What the system calls it by.
    _element: CFRetained<AXUIElement>,
}

impl Control {
    /// The program of the process.
    pub(super) fn OfProcess(process: i32) -> Self {
        Self {
            // SAFETY: The function takes any number.
            _element: unsafe { AXUIElement::new_application(process) },
        }
    }

    /// The control at the point of the screen. It asks the main thread of the program, so another thread has to ask
    /// when that is this program.
    pub(super) fn At(left: f32, top: f32) -> Option<Self> {
        let mut found: *const AXUIElement = null();

        // SAFETY: The system writes the control there, which then belongs to the caller, or nothing.
        let element = unsafe {
            let screen = AXUIElement::new_system_wide();
            let answer = screen.copy_element_at_position(left, top, NonNull::from(&mut found));
            NonNull::new(found.cast_mut())
                .filter(|_| answer == AXError::Success)
                .map(|found| CFRetained::from_raw(found))
        };

        element.map(|element| Self { _element: element })
    }

    /// The text of the attribute.
    pub(super) fn Text(&self, name: &str) -> Option<String> {
        self.Read::<CFString>(name).map(|text| text.to_string())
    }

    /// Whether the attribute is true.
    pub(super) fn IsTrue(&self, name: &str) -> bool {
        self.Read::<CFBoolean>(name).is_some_and(|value| value.as_bool())
    }

    /// Whether the control has the role.
    pub(super) fn IsOfRole(&self, role: &str) -> bool {
        self.Text("AXRole").as_deref() == Some(role)
    }

    /// The control that the attribute names.
    pub(super) fn Part(&self, name: &str) -> Option<Self> {
        self.Read(name).map(|element| Self { _element: element })
    }

    /// The controls that the attribute lists.
    pub(super) fn Parts(&self, name: &str) -> Vec<Self> {
        let Some(list) = self.Read::<CFArray>(name) else {
            return Vec::new();
        };
        // SAFETY: The list of an attribute holds objects of Core Foundation.
        let list = unsafe { CFRetained::cast_unchecked::<CFArray<CFType>>(list) };
        let elements = list.iter().filter_map(|part| part.downcast().ok());
        elements.map(|element| Self { _element: element }).collect()
    }

    /// Presses the button.
    pub(super) fn Press(&self) -> Result<(), Box<dyn Error>> {
        // SAFETY: The system answers with an error for a control that is no button.
        let answer = unsafe { self._element.perform_action(&CFString::from_static_str("AXPress")) };

        if answer == AXError::Success {
            return Ok(());
        }

        Err(format!("The accessibility interface gives the error {} for a press.", answer.0).into())
    }

    /// Gives the attribute the value. Gives an error for a control that takes no such value.
    pub(super) fn Write(&self, name: &str, value: &CFType) -> Result<(), Box<dyn Error>> {
        // SAFETY: The system checks the type of the value.
        let answer = unsafe { self._element.set_attribute_value(&CFString::from_str(name), value) };

        if answer == AXError::Success {
            return Ok(());
        }

        Err(format!("The accessibility interface gives the error {} for {name}.", answer.0).into())
    }

    /// The value of the attribute, or none when the control has none of this type.
    fn Read<Value: ConcreteType + 'static>(&self, name: &str) -> Option<CFRetained<Value>> {
        let mut found: *const CFType = null();

        // SAFETY: The system writes the value there, which then belongs to the caller, or nothing.
        let value = unsafe {
            let answer = self
                ._element
                .copy_attribute_value(&CFString::from_str(name), NonNull::from(&mut found));
            NonNull::new(found.cast_mut())
                .filter(|_| answer == AXError::Success)
                .map(|found| CFRetained::from_raw(found))
        };

        value.and_then(|value| value.downcast().ok())
    }
}