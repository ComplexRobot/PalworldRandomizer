//! The wait until the app took its input. No message to a window waits behind the input for that window. But SendInput
//! returns only once each window has its input, because it asks the hooks of all programs meanwhile. So the app took
//! the input once each thread that has a window of the app waits for its next message.
//!
//! The threads of WebView2 wait for a message or another event, and Windows does not tell which. One that waits only
//! for another event answers no message, so each thread has to answer one too.

use crate::Windows::Window::{Ask, Describe, ThreadOf};
use std::collections::{BTreeMap, BTreeSet};
use std::error::Error;
use std::thread::sleep;
use std::time::{Duration, Instant};
use windows::Wdk::System::SystemInformation::{NtQuerySystemInformation, SystemProcessInformation};
use windows::Win32::Foundation::{HWND, STATUS_INFO_LENGTH_MISMATCH};
use windows::Win32::System::WindowsProgramming::{SYSTEM_PROCESS_INFORMATION, SYSTEM_THREAD_INFORMATION};
use windows::Win32::UI::WindowsAndMessaging::WM_NULL;

/// The longest wait until the threads wait.
const _limit: Duration = Duration::from_secs(5);

/// The time between two looks.
const _lookPause: Duration = Duration::from_millis(1);

/// The number of looks in a row at which all threads have to wait. One thread can hand its work to another between the
/// looks at the two.
const _leastLooks: usize = 2;

/// The state of a thread that waits.
const _waiting: u32 = 5;

/// The reasons of a thread that waits for a message, and of one that waits for a message or another event.
const _messageReasons: [u32; 2] = [13, 6];

/// The bytes for the threads of the machine at the first look.
const _firstSize: usize = 0x80000;

/// Returns once the thread of each window waits for its next message. Gives an error when that takes too long.
pub(super) fn WaitFor(windows: &[HWND]) -> Result<(), Box<dyn Error>> {
    // A window that is gone gives the thread 0, and so do the threads that Windows runs when nothing else does.
    let threads = windows.iter().map(|&window| ThreadOf(window));
    let threads: BTreeSet<_> = threads.filter(|&thread| thread != 0).collect();
    let end = Instant::now() + _limit;
    let mut looks = 0;
    let isAnswering = |&window: &HWND| {
        let answer = Ask(window, WM_NULL, 0, 0, _limit.as_millis() as u32);
        answer.is_some() || ThreadOf(window) == 0
    };

    while looks < _leastLooks {
        let busy = FindBusy(&threads)?;
        let isResting = busy.is_empty() && windows.iter().all(isAnswering);
        looks = if isResting { looks + 1 } else { 0 };

        if looks == 0 && Instant::now() > end {
            let own = windows.iter().filter_map(|&window| {
                let (state, reason) = busy.get(&ThreadOf(window))?;
                Some(format!("\n{}: state {state}, reason {reason}", Describe(window)))
            });
            return Err(format!(
                "The threads of the app did not come to rest within {_limit:?}. These windows belong to busy ones: {}",
                own.collect::<String>()
            )
            .into());
        }

        sleep(_lookPause);
    }

    Ok(())
}

/// Whether the state and the reason are those of a thread that waits for its next message.
fn IsWaiting((state, reason): (u32, u32)) -> bool {
    state == _waiting && _messageReasons.contains(&reason)
}

/// Those of the threads that do something else than to wait for their next message, with the state of each and the
/// reason of its wait. A thread that ended is none of them.
fn FindBusy(threads: &BTreeSet<u32>) -> Result<BTreeMap<u32, (u32, u32)>, Box<dyn Error>> {
    let mut busy = BTreeMap::new();
    let mut data = vec![0_u64; _firstSize / size_of::<u64>()];
    let mut used = 0;

    loop {
        let size = u32::try_from(size_of_val(data.as_slice()))?;
        let start = data.as_mut_ptr();
        // SAFETY: The function writes no more bytes than the size says.
        let status = unsafe { NtQuerySystemInformation(SystemProcessInformation, start.cast(), size, &raw mut used) };

        if status != STATUS_INFO_LENGTH_MISMATCH {
            status.ok()?;
            break;
        }

        data.resize(data.len() * 2, 0);
    }

    let mut place = 0;

    loop {
        // SAFETY: Windows wrote a process at each such place, with its threads right behind it.
        let (process, own) = unsafe {
            let process = data.as_ptr().byte_add(place).cast::<SYSTEM_PROCESS_INFORMATION>();
            let first = process.add(1).cast::<SYSTEM_THREAD_INFORMATION>();
            (
                &*process,
                std::slice::from_raw_parts(first, (*process).NumberOfThreads as usize),
            )
        };
        let known = own.iter().map(|thread| {
            let number = thread.ClientId.UniqueThread.0 as u32;
            (number, (thread.ThreadState, thread.WaitReason))
        });
        busy.extend(known.filter(|(number, wait)| threads.contains(number) && !IsWaiting(*wait)));

        if process.NextEntryOffset == 0 {
            return Ok(busy);
        }

        place += process.NextEntryOffset as usize;
    }
}