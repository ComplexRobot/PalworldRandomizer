//! A dump of a process, which a debugger opens.

use crate::Windows::Process::Process;
use std::error::Error;
use std::fs::File;

/// Writes the stacks and times of all threads of the process of the number into the file at the path. With hasMemory,
/// the dump also holds the memory that is the process's own, but not the code of its programs.
pub fn Save(number: u32, path: &str, hasMemory: bool) -> Result<(), Box<dyn Error>> {
    Ok(Process::Dump(number, &File::create(path)?, hasMemory)?)
}