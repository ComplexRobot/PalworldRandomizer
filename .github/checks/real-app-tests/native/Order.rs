//! The orders of the driver.

use std::io::{BufRead, Error, Result};

/// An order of the driver.
pub(crate) struct Order {
    /// What the order asks for.
    pub Letter: char,
    /// The number that the answer names.
    pub Number: i64,
    /// What the order needs.
    pub Rest: String,
}

impl Order {
    /// Reads the next order. Gives none once the driver ended.
    pub(crate) fn Read(reader: &mut impl BufRead) -> Result<Option<Self>> {
        let mut line = String::new();

        if reader.read_line(&mut line)? == 0 {
            return Ok(None);
        }

        let mut parts = line.trim_end_matches(['\r', '\n']).splitn(3, ' ');
        let letter = parts.next().and_then(|part| part.chars().next());
        let number = parts.next().and_then(|part| part.parse().ok());
        let rest = parts.next().unwrap_or_default().to_owned();
        let order = letter.zip(number).map(|(letter, number)| Self {
            Letter: letter,
            Number: number,
            Rest: rest,
        });
        order
            .map(Some)
            .ok_or_else(|| Error::other(format!("The driver sent an unknown order: {line}")))
    }

    /// Reads the script that follows the line of the order, which names its length in bytes.
    #[cfg(unix)]
    pub(crate) fn ReadScript(&self, reader: &mut impl BufRead) -> Result<String> {
        let mut script = vec![0; self.Rest.parse().map_err(Error::other)?];
        reader.read_exact(&mut script)?;
        String::from_utf8(script).map_err(Error::other)
    }
}