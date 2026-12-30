//! What the native part answers to an order.

use std::error::Error;

/// The value of an order that is done and has nothing to tell.
pub const Nothing: &str = "null";

/// What an order gives: its value, or the reason of its failure.
pub(crate) type Answer = Result<String, Box<dyn Error>>;