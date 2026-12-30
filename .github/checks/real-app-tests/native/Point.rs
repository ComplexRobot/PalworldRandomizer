//! The reading of a point.

use std::error::Error;
use std::str::FromStr;

/// Reads a point of the screen, as its left and its top with a comma between them.
pub(crate) fn ReadPoint<Number: FromStr<Err: Error + 'static>>(text: &str) -> Result<(Number, Number), Box<dyn Error>> {
    let (left, top) = text
        .split_once(',')
        .ok_or_else(|| format!("\"{text}\" is no point, which has a comma."))?;
    Ok((left.parse()?, top.parse()?))
}