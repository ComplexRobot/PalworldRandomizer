//! Exact waits.

use std::hint::spin_loop;
use std::thread::sleep;
use std::time::{Duration, Instant};

/// The time between two looks at the windows. No single event of a system tells of each change.
pub const LookPause: Duration = Duration::from_millis(4);

/// A wait of this time does not sleep at all, because a sleep can end later than that. On a Mac of GitHub it can end
/// much later.
const _shortest: Duration = Duration::from_millis(if cfg!(target_os = "macos") { 10 } else { 2 });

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

/// Waits exactly as long as told. A sleep can end late, so it takes only half of the time beyond the shortest one, and
/// a loop takes the rest.
pub(crate) fn Wait(time: Duration) {
    let end = Instant::now() + time;

    if time > _shortest {
        sleep((time - _shortest) / 2);
    }

    while Instant::now() < end {
        spin_loop();
    }
}