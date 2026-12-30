//! The program beside the app under test, see `Program`.

use NativePart::Program;
use std::error::Error;

/// Follows the orders of the driver until it ends.
fn main() -> Result<(), Box<dyn Error>> {
    Program::Run()
}