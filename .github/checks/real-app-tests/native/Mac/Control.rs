//! The accessibility interface of macOS, which knows the controls of every program.

use objc2_application_services::{AXError, AXUIElement};
use objc2_core_foundation::{CFArray, CFBoolean, CFRetained, CFString, CFType, ConcreteType, Type};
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

    /// The control at the point of the screen, or none without one. It asks the main thread of the program, so another
    /// thread has to ask when that is this program.
    pub(super) fn At(left: f32, top: f32) -> Result<Option<Self>, Box<dyn Error>> {
        let mut found: *const AXUIElement = null();

        // SAFETY: The system writes the control there, which then belongs to the caller, or nothing.
        let element = unsafe {
            let screen = AXUIElement::new_system_wide();
            let answer = screen.copy_element_at_position(left, top, NonNull::from(&mut found));
            Found(answer, found, "the control at a point")?
        };

        Ok(element.map(|element| Self { _element: element }))
    }

    /// The text of the attribute.
    pub(super) fn Text(&self, name: &str) -> Result<Option<String>, Box<dyn Error>> {
        Ok(self.Read::<CFString>(name)?.map(|text| text.to_string()))
    }

    /// The text that the control shows as its value.
    pub(super) fn Value(&self) -> Result<Option<String>, Box<dyn Error>> {
        self.Text("AXValue")
    }

    /// Whether the attribute is true.
    pub(super) fn IsTrue(&self, name: &str) -> Result<bool, Box<dyn Error>> {
        Ok(self.Read::<CFBoolean>(name)?.is_some_and(|value| value.as_bool()))
    }

    /// Whether the control has the role.
    pub(super) fn IsOfRole(&self, role: &str) -> Result<bool, Box<dyn Error>> {
        Ok(self.Text("AXRole")?.as_deref() == Some(role))
    }

    /// The control that the attribute names.
    pub(super) fn Part(&self, name: &str) -> Result<Option<Self>, Box<dyn Error>> {
        Ok(self.Read(name)?.map(|element| Self { _element: element }))
    }

    /// The controls that the attribute lists.
    pub(super) fn Parts(&self, name: &str) -> Result<Vec<Self>, Box<dyn Error>> {
        let Some(list) = self.Read::<CFArray>(name)? else {
            return Ok(Vec::new());
        };
        // SAFETY: The list of an attribute holds objects of Core Foundation.
        let list = unsafe { CFRetained::cast_unchecked::<CFArray<CFType>>(list) };
        let elements = list.iter().filter_map(|part| part.downcast().ok());
        Ok(elements.map(|element| Self { _element: element }).collect())
    }

    /// The first thing that the function finds at one of the controls that the attribute lists.
    pub(super) fn FindIn<Value>(
        &self,
        name: &str,
        find: impl Fn(Self) -> Result<Option<Value>, Box<dyn Error>>,
    ) -> Result<Option<Value>, Box<dyn Error>> {
        let found = self.Parts(name)?.into_iter().map(find).find_map(Result::transpose);
        found.transpose()
    }

    /// The first thing that the function finds at one of the parts right inside the control.
    pub(super) fn FindPart<Value>(
        &self,
        find: impl Fn(Self) -> Result<Option<Value>, Box<dyn Error>>,
    ) -> Result<Option<Value>, Box<dyn Error>> {
        self.FindIn("AXChildren", find)
    }

    /// Presses the button.
    pub(super) fn Press(&self) -> Result<(), Box<dyn Error>> {
        // SAFETY: The system answers with an error for a control that is no button.
        let answer = unsafe { self._element.perform_action(&CFString::from_static_str("AXPress")) };
        Check(answer, "a press")
    }

    /// Gives the attribute the value. Gives an error for a control that takes no such value.
    pub(super) fn Write(&self, name: &str, value: &CFType) -> Result<(), Box<dyn Error>> {
        // SAFETY: The system checks the type of the value.
        let answer = unsafe { self._element.set_attribute_value(&CFString::from_str(name), value) };
        Check(answer, name)
    }

    /// The value of the attribute, or none when the control has none of this type. Gives an error when the control does
    /// not answer, or is gone.
    fn Read<Value: ConcreteType + 'static>(&self, name: &str) -> Result<Option<CFRetained<Value>>, Box<dyn Error>> {
        let mut found: *const CFType = null();

        // SAFETY: The system writes the value there, which then belongs to the caller, or nothing.
        let value = unsafe {
            let answer = self
                ._element
                .copy_attribute_value(&CFString::from_str(name), NonNull::from(&mut found));
            Found(answer, found, name)?
        };

        Ok(value.and_then(|value| value.downcast().ok()))
    }
}

/// What the system wrote for the caller, or none where it has nothing of the name.
unsafe fn Found<Value: Type>(
    answer: AXError,
    found: *const Value,
    name: &str,
) -> Result<Option<CFRetained<Value>>, Box<dyn Error>> {
    if matches!(answer, AXError::NoValue | AXError::AttributeUnsupported) {
        return Ok(None);
    }

    Check(answer, name)?;
    // SAFETY: The system hands the caller what it found, or null.
    Ok(NonNull::new(found.cast_mut()).map(|found| unsafe { CFRetained::from_raw(found) }))
}

/// The answer of the accessibility interface as a result.
fn Check(answer: AXError, name: &str) -> Result<(), Box<dyn Error>> {
    if answer == AXError::Success {
        return Ok(());
    }

    Err(format!("The accessibility interface gives the error {} for {name}.", answer.0).into())
}