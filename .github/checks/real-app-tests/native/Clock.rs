//! Exact waits.

use std::hint::spin_loop;
use std::thread::sleep;
use std::time::{Duration, Instant};

/// The longest time by which a sleep ends late. On a Mac of GitHub it is long.
const _late: Duration = Duration::from_millis(if cfg!(target_os = "macos") { 10 } else { 2 });

/// Waits exactly as long as told. A sleep can last several times longer, so the end of the time is a loop.
pub(crate) fn Wait(time: Duration) {
    let end = Instant::now() + time;

    if time > _late {
        sleep((time - _late) / 2);
    }

    while Instant::now() < end {
        spin_loop();
    }
}