//! Exact waits.

use std::hint::spin_loop;
use std::thread::sleep;
use std::time::{Duration, Instant};

/// The longest time by which a sleep ends late. On a Mac of GitHub it is long.
const _late: Duration = Duration::from_millis(if cfg!(target_os = "macos") { 10 } else { 2 });

/// The time between two tries of `Repeat`.
const _tryPause: Duration = Duration::from_millis(10);

/// Does the act until it succeeds, for as long as the limit. Gives the reason of the last failure otherwise.
pub(crate) fn Repeat<Value, Failure>(
    limit: Duration,
    mut act: impl FnMut() -> Result<Value, Failure>,
) -> Result<Value, Failure> {
    let end = Instant::now() + limit;

    loop {
        let result = act();

        if result.is_ok() || Instant::now() > end {
            return result;
        }

        sleep(_tryPause);
    }
}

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