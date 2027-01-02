//! The program beside the app under test, see `Program`.

use NativePart::Program;
use std::error::Error;

/// Does what `Program` has for this system and the arguments.
fn main() -> Result<(), Box<dyn Error>> {
    Program::Run()
}