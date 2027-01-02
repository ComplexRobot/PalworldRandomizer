//! What the probes of Linux and macOS have in common.

use crate::Answer::Answer;
use crate::Clock::LookPause;
use crate::Driver::Driver;
use crate::Order::Order;
use crate::ProbeOrder::ProbeOrder;
use std::env::var_os;
use std::error::Error;
use std::fmt::Debug;
use std::fs::read_to_string;
use std::io::{BufReader, Read as _};
use std::os::unix::net::UnixStream;
use std::sync::Arc;
use std::thread::{sleep, spawn};
use std::time::{Duration, Instant};

/// The variable with the socket on which the driver listens.
pub const SocketVariable: &str = "PROBE_SOCKET";

/// The variable with the path of the script of the driver.
const _scriptVariable: &str = "PROBE_SCRIPT";

/// The script world that the probe and the driver share, which the app cannot see.
pub const World: &str = "probe";

/// How long something stays the same until it rests: more than two frames of a screen.
const _restTime: Duration = Duration::from_millis(40);

/// The longest wait until something rests.
const _restLimit: Duration = Duration::from_secs(5);

/// Writes into the log of the driver why the probe does not work. It goes on, because the app has to run without it.
pub(crate) fn Report(result: Result<(), Box<dyn Error>>) {
    if let Err(failure) = result {
        eprintln!("The probe does not work: {failure}");
    }
}

/// The script of the driver, which each page gets in the world of the probe.
pub(crate) fn ReadScript() -> Result<String, Box<dyn Error>> {
    Ok(read_to_string(
        var_os(_scriptVariable).ok_or("The driver named no script.")?,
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
        sleep(LookPause);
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
    obey: impl Fn(&mut Tools, &Order<ProbeOrder>) -> Option<Answer> + Send + 'static,
    hand: impl Fn(Order<ProbeOrder>) + Send + 'static,
) {
    spawn(move || {
        Report(prepare().and_then(|tools| Follow(stream, &driver, tools, obey, hand)));
    });
}

/// Reads each order, does it and answers it.
fn Follow<Tools>(
    stream: UnixStream,
    driver: &Driver<UnixStream>,
    mut tools: Tools,
    obey: impl Fn(&mut Tools, &Order<ProbeOrder>) -> Option<Answer>,
    hand: impl Fn(Order<ProbeOrder>),
) -> Result<(), Box<dyn Error>> {
    let mut reader = BufReader::new(stream);

    while let Some(order) = Order::<ProbeOrder>::Read(&mut reader)? {
        let order = if matches!(order.Kind, ProbeOrder::Evaluate | ProbeOrder::EvaluateInApp) {
            let mut script = vec![0; order.Rest.parse()?];
            reader.read_exact(&mut script)?;
            Order {
                Rest: String::from_utf8(script)?,
                ..order
            }
        } else {
            order
        };

        if let Some(answer) = obey(&mut tools, &order) {
            driver.Answer(order.Number, answer);
        } else {
            hand(order);
        }
    }

    Ok(())
}