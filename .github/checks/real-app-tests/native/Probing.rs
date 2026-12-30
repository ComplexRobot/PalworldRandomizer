//! What the probes of Linux and macOS have in common.

use crate::Answer::Answer;
use crate::Driver::Driver;
use crate::Order::Order;
use std::env::var_os;
use std::error::Error;
use std::fmt::Debug;
use std::fs::read_to_string;
use std::io::BufReader;
use std::os::unix::net::UnixStream;
use std::sync::Arc;
use std::thread::{sleep, spawn};
use std::time::{Duration, Instant};

/// The variable with the socket on which the driver listens.
pub const SocketVariable: &str = "PROBE_SOCKET";

/// The script world that the probe and the driver share, which the app cannot see.
pub const World: &str = "probe";

/// The time between two looks at the windows. No single event tells of each change.
pub const LookPause: Duration = Duration::from_millis(4);

/// How long something stays the same until it rests: more than two frames of a screen.
const _restTime: Duration = Duration::from_millis(40);

/// The longest wait until something rests.
const _restLimit: Duration = Duration::from_secs(5);

/// The time between two looks at it.
const _restPause: Duration = Duration::from_millis(4);

/// The script of the driver, which each page gets in the world of the probe.
pub(crate) fn ReadScript() -> Result<String, Box<dyn Error>> {
    Ok(read_to_string(
        var_os("PROBE_SCRIPT").ok_or("The driver named no script.")?,
    )?)
}

/// Waits until the look gives the same for a while. Gives an error when that takes too long.
pub(crate) fn WaitForRest<Place: PartialEq + Debug>(
    mut look: impl FnMut() -> Result<Place, Box<dyn Error>>,
) -> Result<(), Box<dyn Error>> {
    let end = Instant::now() + _restLimit;
    let mut last = look()?;
    let mut start = Instant::now();

    while start.elapsed() < _restTime {
        sleep(_restPause);
        let place = look()?;

        if place != last {
            last = place;
            start = Instant::now();
        }

        if Instant::now() > end {
            return Err(format!("The window did not come to rest within {_restLimit:?}, but is at {last:?}.").into());
        }
    }

    Ok(())
}

/// Takes the orders of the driver on a thread of its own until the driver ends. `obey` runs on that thread, so that the
/// app handles one input while the next one comes. It gives the answer, or none for an order that `hand` takes, which
/// brings it to the main thread. `prepare` runs first and gives what `obey` works with.
pub(crate) fn Listen<Tools>(
    stream: UnixStream,
    driver: Arc<Driver<UnixStream>>,
    prepare: impl FnOnce() -> Result<Tools, Box<dyn Error>> + Send + 'static,
    obey: impl Fn(&mut Tools, &Order) -> Option<Answer> + Send + 'static,
    hand: impl Fn(Order) + Send + 'static,
) {
    spawn(move || {
        if let Err(failure) = prepare().and_then(|tools| Follow(stream, &driver, tools, obey, hand)) {
            eprintln!("The probe stopped: {failure}");
        }
    });
}

/// Reads each order, does it and answers it.
fn Follow<Tools>(
    stream: UnixStream,
    driver: &Driver<UnixStream>,
    mut tools: Tools,
    obey: impl Fn(&mut Tools, &Order) -> Option<Answer>,
    hand: impl Fn(Order),
) -> Result<(), Box<dyn Error>> {
    let mut reader = BufReader::new(stream);

    while let Some(mut order) = Order::Read(&mut reader)? {
        // These two orders name the length of a script, which follows them.
        if matches!(order.Letter, 'E' | 'A') {
            order.Rest = order.ReadScript(&mut reader)?;
        }

        if let Some(answer) = obey(&mut tools, &order) {
            driver.Answer(order.Number, answer);
        } else {
            hand(order);
        }
    }

    Ok(())
}