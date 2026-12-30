//! The orders of the driver.

use serde::Deserialize;
use serde::de::value::{Error as ValueError, StrDeserializer};
use serde::de::{DeserializeOwned, IntoDeserializer as _};
use std::error::Error;
use std::io::BufRead;

/// An order of the driver. The kinds are those of the program that takes it.
pub(crate) struct Order<Kind> {
    /// What the order asks for.
    pub Kind: Kind,
    /// The number that the answer names.
    pub Number: i64,
    /// What the order needs.
    pub Rest: String,
}

impl<Kind: DeserializeOwned> Order<Kind> {
    /// Reads the next order: a letter for its kind, its number and what it needs, with a space between them. Gives none
    /// once the driver ended.
    pub(crate) fn Read(reader: &mut impl BufRead) -> Result<Option<Self>, Box<dyn Error>> {
        let mut line = String::new();

        if reader.read_line(&mut line)? == 0 {
            return Ok(None);
        }

        let line = line.trim_end_matches(['\r', '\n']);
        let mut parts = line.splitn(3, ' ');
        let (letter, number) = parts
            .next()
            .zip(parts.next())
            .ok_or_else(|| format!("The driver sent an order without a number: {line}"))?;
        Ok(Some(Self {
            Kind: ReadName(letter)?,
            Number: number.parse()?,
            Rest: parts.next().unwrap_or_default().to_owned(),
        }))
    }
}

/// The value of the enumeration that has the name. The failure tells the names that it has.
pub(crate) fn ReadName<Kind: for<'text> Deserialize<'text>>(name: &str) -> Result<Kind, ValueError> {
    let name: StrDeserializer<'_, ValueError> = name.into_deserializer();
    Kind::deserialize(name)
}