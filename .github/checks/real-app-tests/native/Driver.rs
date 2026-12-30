//! The connection to the driver.

use serde::Serialize;
use serde_json::json;
use std::collections::HashMap;
use std::fmt::Display;
use std::io::{Error, Write};
use std::sync::{Mutex, PoisonError};

/// The value of an order that is done and has nothing to tell.
pub const Nothing: &str = "null";

/// Where the lines for the driver go. Several threads write them.
pub(crate) struct Driver<Output: Write> {
    /// The connection.
    _output: Mutex<Output>,
}

impl<Output: Write> Driver<Output> {
    /// Writes to the output from now on.
    pub(crate) fn New(output: Output) -> Self {
        Self {
            _output: Mutex::new(output),
        }
    }

    /// Tells the value by its name.
    pub(crate) fn Tell(&self, name: &str, value: &impl Serialize) {
        self.Send(&HashMap::from([(name, value)]));
    }

    /// Answers the order of the number with the value or with the reason of its failure.
    pub(crate) fn Answer<Failure: Display>(&self, number: i64, answer: Result<String, Failure>) {
        self.Send(&match answer {
            Ok(value) => json!({ "Id": number, "Value": value }),
            Err(failure) => json!({ "Id": number, "Error": failure.to_string() }),
        });
    }

    /// Sends the line. Nobody needs it once the driver ended.
    fn Send(&self, line: &impl Serialize) {
        let mut output = self._output.lock().unwrap_or_else(PoisonError::into_inner);
        let text = serde_json::to_string(line).map_err(Error::other);
        let written = text.and_then(|text| output.write_all(format!("{text}\n").as_bytes()));

        if let Err(failure) = written.and_then(|()| output.flush()) {
            eprintln!("The native part cannot reach the driver: {failure}");
        }
    }
}