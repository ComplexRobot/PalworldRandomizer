//! What the driver knows already.

use crate::Driver::Driver;
use serde::Serialize;
use std::io::Write;

/// The value of a name that the driver got last.
pub(crate) struct LastTold<Value: PartialEq + Serialize> {
    /// The name.
    _name: &'static str,
    /// The value, or none before the first one.
    _value: Option<Value>,
}

impl<Value: PartialEq + Serialize> LastTold<Value> {
    /// Tells the values of the name.
    pub(crate) fn New(name: &'static str) -> Self {
        Self {
            _name: name,
            _value: None,
        }
    }

    /// Tells the driver the value when it differs from the last one.
    pub(crate) fn Tell(&mut self, driver: &Driver<impl Write>, value: Value) {
        if self._value.as_ref() != Some(&value) {
            driver.Tell(self._name, &value);
            self._value = Some(value);
        }
    }
}