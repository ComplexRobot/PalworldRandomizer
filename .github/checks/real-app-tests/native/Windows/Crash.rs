//! The crash of an app at this moment. Windows keeps the process of the app until the dump is written, which mostly
//! takes 0.3 seconds, and the exit code comes only after that.

use crate::Clock::LookPause;
use crate::Windows::AppWindows::AppWindows;
use crate::Windows::Process::Process;
use crate::Windows::Relative::AllProcesses;
use crate::Windows::Text::TextToZero;
use std::thread::sleep;
use std::time::{Duration, Instant};
use windows::core::Result;

/// The program of Windows that works on a crashed process.
const _reporter: &str = "WerFault.exe";

/// What stands before the number of the crashed process in its command line.
const _numberStart: &str = "-p";

/// The longest wait for that program while the app does not answer. In a trial, the program came 0.6 seconds after the
/// first crash on a machine, and within 0.02 seconds after each later one.
const _limit: Duration = Duration::from_secs(2);

/// Whether the app of the number crashes now. An app that answers and has no such program counts as healthy. That
/// misses an access violation outside the main thread in the last milliseconds of a check when it is the first crash on
/// the machine.
pub(super) fn IsUnderWay(app: u32, windows: &AppWindows) -> Result<bool> {
    let end = Instant::now() + _limit;

    loop {
        if IsReported(app)? {
            return Ok(true);
        }

        if windows.IsAnswering()? || Instant::now() > end {
            return Ok(false);
        }

        sleep(LookPause);
    }
}

/// Whether the program of Windows works on the process of the number.
fn IsReported(number: u32) -> Result<bool> {
    let number = number.to_string();
    let entries = AllProcesses()?.into_iter();
    let reporters = entries.filter(|entry| TextToZero(&entry.szExeFile) == _reporter);
    let mut answers = reporters.map(|entry| {
        let line = Process::Ask(entry.th32ProcessID, Process::CommandLine)?.unwrap_or_default();
        let words: Vec<_> = line.split_whitespace().collect();
        Ok(words.windows(2).any(|pair| pair == [_numberStart, number.as_str()]))
    });
    answers.find(|answer| *answer != Ok(false)).unwrap_or(Ok(false))
}