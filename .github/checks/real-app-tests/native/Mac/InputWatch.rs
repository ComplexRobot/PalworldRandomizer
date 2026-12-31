//! Hears what becomes of the input of `Input`: which events the app takes, and which marks the window server does.

use crate::Mac::Input::Input;
use crate::Mac::Method::Replace;
use crate::Mac::TakenEvent::TakenEvent;
use block2::RcBlock;
use objc2::runtime::{Bool, Imp, Sel};
use objc2::{ClassType as _, sel};
use objc2_app_kit::{NSApplication, NSEvent, NSEventMask};
use objc2_core_foundation::{CFMachPort, CFRunLoop, kCFRunLoopCommonModes};
use objc2_core_graphics::{
    CGEvent, CGEventTapLocation, CGEventTapOptions, CGEventTapPlacement, CGEventTapProxy, CGEventType,
};
use objc2_foundation::{NSDate, NSString};
use std::error::Error;
use std::ffi::c_void;
use std::mem::transmute;
use std::ptr::{NonNull, from_ref};
use std::sync::mpsc::{Receiver, RecvTimeoutError, Sender, channel};
use std::thread;
use std::time::{Duration, Instant};

/// The longest wait until the app or the window server took the input.
const _limit: Duration = Duration::from_secs(5);

/// The wait for the input itself until a mark goes out, and for a mark until the next one does.
const _markPause: Duration = Duration::from_millis(100);

/// The method by which AppKit takes each event of the app, those of its own loops during a press included.
type Take =
    unsafe extern "C-unwind" fn(*mut NSApplication, Sel, NSEventMask, *mut NSDate, *mut NSString, Bool) -> *mut NSEvent;

/// Hears the events.
pub(super) struct InputWatch {
    /// The events that the app took.
    _app: Receiver<TakenEvent>,
    /// The marks that the window server took, or why nobody hears them.
    _server: Result<Receiver<i64>, Box<dyn Error>>,
}

impl InputWatch {
    /// Hears the events from now on.
    pub(super) fn Start() -> Result<Self, Box<dyn Error>> {
        let (fromApp, app) = channel();
        HearApp(fromApp)?;
        Ok(Self {
            _app: app,
            _server: HearServer(),
        })
    }

    /// Waits until the app took all input before this call. The input itself tells that. Where it does not, because it
    /// went to another program, a mark does.
    ///
    /// During the drag of a file, the window server keeps every event from the apps. This then waits for the server
    /// alone.
    pub(super) fn WaitFor(&self, input: &mut Input) -> Result<(), Box<dyn Error>> {
        let end = Instant::now() + _limit;

        while !input.IsFileDragged() {
            match self._app.recv_timeout(_markPause) {
                Ok(event) if input.IsLast(&event) => return Ok(()),
                Ok(_) => (),
                Err(RecvTimeoutError::Timeout) if Instant::now() < end => {
                    input.Mark()?;
                }
                Err(failure) => {
                    return Err(format!("The app did not take the input within {_limit:?}: {failure}").into());
                }
            }
        }

        self.WaitForServer(input)
    }

    /// Waits until the window server took all input before this call.
    fn WaitForServer(&self, input: &mut Input) -> Result<(), Box<dyn Error>> {
        let marks = self._server.as_ref().map_err(ToString::to_string)?;
        let own = input.Mark()?;
        let end = Instant::now() + _limit;

        loop {
            let mark = marks
                .recv_timeout(end.saturating_duration_since(Instant::now()))
                .map_err(|failure| format!("The window server did not take the input within {_limit:?}: {failure}"))?;

            if mark >= own {
                return Ok(());
            }
        }
    }
}

/// Stands before the method by which AppKit takes the events. Hands each event of `Input` to the sender when the app
/// takes it, and keeps the marks from the app.
fn HearApp(sender: Sender<TakenEvent>) -> Result<(), Box<dyn Error>> {
    let selector = sel!(nextEventMatchingMask:untilDate:inMode:dequeue:);
    let method = NSApplication::class()
        .instance_method(selector)
        .ok_or("AppKit takes its events in another way.")?;
    // SAFETY: AppKit declares the method with these types.
    let next = unsafe { transmute::<Imp, Take>(method.implementation()) };
    let take = RcBlock::new(
        move |app: *mut NSApplication, kinds: NSEventMask, end: *mut NSDate, mode: *mut NSString, isTaken: Bool| {
            loop {
                // SAFETY: The arguments are those of the app, and the method gives an event that lives, or null.
                let (event, own) = unsafe {
                    let event = next(app, selector, kinds, end, mode, isTaken);
                    (event, event.as_ref().and_then(NSEvent::CGEvent))
                };
                let Some(taken) = own.and_then(|own| TakenEvent::Of(&own)) else {
                    return event;
                };

                if isTaken.as_bool() {
                    // Nobody waits for an event once the driver ended.
                    sender.send(taken).unwrap_or_default();
                }

                if !taken.IsMark {
                    return event;
                }

                if !isTaken.as_bool() {
                    // SAFETY: The arguments are those of the app. This takes the mark at which the app only looked.
                    unsafe {
                        next(app, selector, kinds, end, mode, Bool::YES);
                    }

                    sender.send(taken).unwrap_or_default();
                }
            }
        },
    );

    // SAFETY: The block takes what the method takes, without the selector, and gives what it gives.
    unsafe { Replace(NSApplication::class(), selector, &take) }
}

/// Gives each mark that the window server takes from now on. Gives an error when the server does not allow that.
fn HearServer() -> Result<Receiver<i64>, Box<dyn Error>> {
    let ((sender, marks), (starter, start)) = (channel(), channel());
    thread::spawn(move || {
        if let Err(failure) = FollowServer(&sender, &starter) {
            starter.send(Some(failure.to_string())).unwrap_or_default();
        }
    });
    start
        .recv_timeout(_limit)?
        .map_or(Ok(marks), |failure| Err(failure.into()))
}

/// Hands the sender each mark that the window server takes, on this thread, until the app ends. Hands the starter
/// nothing once that begins.
fn FollowServer(sender: &Sender<i64>, starter: &Sender<Option<String>>) -> Result<(), Box<dyn Error>> {
    /// Hands the mark over, if the event is one. The server ignores what the function gives.
    unsafe extern "C-unwind" fn Hear(
        _: CGEventTapProxy,
        _: CGEventType,
        event: NonNull<CGEvent>,
        sender: *mut c_void,
    ) -> *mut CGEvent {
        // SAFETY: The event lives during the call, and the sender as long as the thread hears events.
        let (own, sender) = unsafe { (event.as_ref(), &*sender.cast::<Sender<i64>>()) };

        if let Some(mark) = TakenEvent::Of(own).filter(|taken| taken.IsMark) {
            sender.send(mark.Number).unwrap_or_default();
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
    let threadLoop = CFRunLoop::current().ok_or("The thread that hears the window server has no loop.")?;
    // SAFETY: The system has the name from its start on.
    threadLoop.add_source(source.as_deref(), unsafe { kCFRunLoopCommonModes });
    starter.send(None)?;
    CFRunLoop::run();
    Ok(())
}