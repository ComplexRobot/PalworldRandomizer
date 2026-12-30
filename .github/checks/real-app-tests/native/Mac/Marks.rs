//! The marks of `Input`, as the window server and the app hear them. Both take the input in the order in which it came.
//! While the server drags a window or a file, it keeps the keys from every app, and with them the marks.

use crate::Mac::Input::Input;
use block2::RcBlock;
use objc2_app_kit::{NSEvent, NSEventMask};
use objc2_core_foundation::{CFMachPort, CFRunLoop, kCFRunLoopCommonModes};
use objc2_core_graphics::{
    CGEvent, CGEventTapLocation, CGEventTapOptions, CGEventTapPlacement, CGEventTapProxy, CGEventType,
};
use std::error::Error;
use std::ffi::c_void;
use std::ptr::{NonNull, from_ref, null_mut};
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender, channel};
use std::thread;
use std::time::{Duration, Instant};

/// The longest wait for a mark.
const _limit: Duration = Duration::from_secs(5);

/// The wait for a mark until the next one goes out.
const _repeatPause: Duration = Duration::from_millis(100);

/// Hears the marks.
pub(super) struct Marks {
    /// The marks that the window server took.
    _server: Receiver<i64>,
    /// The marks that the main thread of the app took.
    _app: Receiver<i64>,
}

impl Marks {
    /// Hears the marks from now on. The main thread calls this.
    pub(super) fn Hear() -> Result<Self, Box<dyn Error>> {
        let ((fromServer, server), (fromApp, app)) = (channel(), channel());
        HearApp(fromApp)?;
        thread::spawn(move || {
            if let Err(failure) = HearServer(&fromServer) {
                eprintln!("The probe hears no marks: {failure}");
            }
        });
        Ok(Self {
            _server: server,
            _app: app,
        })
    }

    /// Waits until the main thread of the app took all input before this call. The window server drops the marks that come
    /// before it has ended a drag, so new ones go out until the app takes one.
    pub(super) fn WaitForApp(&self, input: &mut Input) -> Result<(), Box<dyn Error>> {
        WaitFor(&self._app, input, "The app")
    }

    /// Waits until the window server took all input before this call.
    pub(super) fn WaitForServer(&self, input: &mut Input) -> Result<(), Box<dyn Error>> {
        WaitFor(&self._server, input, "The window server")
    }
}

/// Sends marks until one of them comes. A mark of an earlier call does not count.
fn WaitFor(marks: &Receiver<i64>, input: &mut Input, taker: &str) -> Result<(), Box<dyn Error>> {
    let end = Instant::now() + _limit;
    let first = input.Mark()?;

    loop {
        match marks.recv_timeout(_repeatPause) {
            Ok(mark) if mark >= first => return Ok(()),
            Err(RecvTimeoutError::Timeout) if Instant::now() < end => {
                input.Mark()?;
            }
            Err(failure) => return Err(format!("{taker} did not take the input within {_limit:?}: {failure}").into()),
            Ok(_) => (),
        }
    }
}

/// Has AppKit hand each mark to the sender when the app takes it from its events. No window sees a mark.
fn HearApp(sender: Sender<i64>) -> Result<(), Box<dyn Error>> {
    let hear = RcBlock::new(move |event: NonNull<NSEvent>| {
        // SAFETY: AppKit hands over an event that lives during the call.
        let mark = unsafe { event.as_ref() }
            .CGEvent()
            .and_then(|event| Input::MarkOf(&event));
        let Some(mark) = mark else {
            return event.as_ptr();
        };
        // Nobody waits for a mark once the driver ended.
        sender.send(mark).unwrap_or_default();
        null_mut()
    });

    // SAFETY: The block gives the event that it gets, or null. AppKit keeps it as long as the app runs.
    let monitor = unsafe { NSEvent::addLocalMonitorForEventsMatchingMask_handler(NSEventMask::KeyUp, &hear) };
    monitor.ok_or("AppKit does not tell of the events of the app.")?;
    Ok(())
}

/// Hands the sender each mark that the window server takes, on this thread, until the app ends.
fn HearServer(sender: &Sender<i64>) -> Result<(), Box<dyn Error>> {
    /// Hands the mark over, if the event is one. The server ignores what the function gives.
    unsafe extern "C-unwind" fn Hear(
        _: CGEventTapProxy,
        _: CGEventType,
        event: NonNull<CGEvent>,
        sender: *mut c_void,
    ) -> *mut CGEvent {
        // SAFETY: The event lives during the call, and the sender as long as the thread hears events.
        let (own, sender) = unsafe { (event.as_ref(), &*sender.cast::<Sender<i64>>()) };

        if let Some(mark) = Input::MarkOf(own) {
            sender.send(mark).unwrap_or_default();
        }

        event.as_ptr()
    }

    let (place, options) = (CGEventTapPlacement::TailAppendEventTap, CGEventTapOptions::ListenOnly);
    let events = 1 << CGEventType::KeyUp.0;
    let data = from_ref(sender).cast_mut().cast();
    // SAFETY: The function takes the sender, which lives until the loop below ends.
    let port = unsafe {
        CGEvent::tap_create(
            CGEventTapLocation::SessionEventTap,
            place,
            options,
            events,
            Some(Hear),
            data,
        )
    };
    let port = port.ok_or("The window server does not let the probe hear the input.")?;
    let source = CFMachPort::new_run_loop_source(None, Some(&port), 0);
    let threadLoop = CFRunLoop::current().ok_or("The thread has no loop.")?;
    // SAFETY: The system has the name from its start on.
    threadLoop.add_source(source.as_deref(), unsafe { kCFRunLoopCommonModes });
    CFRunLoop::run();
    Ok(())
}