//! The probe in the app on macOS.

use crate::Answer::{Answer, Nothing};
use crate::Clock::Repeat;
use crate::Driver::Driver;
use crate::InputStep::InputStep;
use crate::LastTold::LastTold;
use crate::Mac::Control::Control;
use crate::Mac::Input::Input;
use crate::Mac::InputWatch::InputWatch;
use crate::Mac::MacWindowState::{MacWindowState, PlacesOf};
use crate::Mac::MainTimer::RepeatOnMain;
use crate::Order::Order;
use crate::Point::ReadPoint;
use crate::ProbeOrder::ProbeOrder;
use crate::Probing::{self, Listen, WaitForRest};
use block2::RcBlock;
use dispatch2::{DispatchQueue, MainThreadBound};
use objc2::rc::Retained;
use objc2::runtime::AnyObject;
use objc2::{MainThreadMarker, MainThreadOnly as _, msg_send};
use objc2_app_kit::{
    NSApplication, NSMenuDidBeginTrackingNotification, NSMenuDidEndTrackingNotification,
    NSWindowDidEnterFullScreenNotification, NSWindowDidExitFullScreenNotification,
};
use objc2_foundation::{NSError, NSNotification, NSNotificationCenter, NSNotificationName, NSString, ns_string};
use objc2_web_kit::{WKContentWorld, WKWebView};
use std::cell::{Cell, RefCell};
use std::error::Error;
use std::os::unix::net::UnixStream;
use std::ptr::NonNull;
use std::sync::Arc;
use std::sync::mpsc::channel;
use std::time::Duration;

/// The longest wait until the app knows of the last move of its window.
const _moveLimit: Duration = Duration::from_secs(5);

/// The longest wait for an answer of the main thread.
const _askLimit: Duration = Duration::from_secs(5);

/// The longest wait for the kind of a control.
const _kindLimit: Duration = Duration::from_secs(1);

/// What the probe knows of the app. Only the main thread uses it, on which alone AppKit and WebKit run.
pub(super) struct Probe {
    /// The connection to the driver.
    _driver: Arc<Driver<UnixStream>>,
    /// The web view with the page of the app.
    _view: Retained<WKWebView>,
    /// The number of open menus.
    _menuCount: Cell<usize>,
    /// Whether the window is in full screen. It has the size of the screen before the animation ends, and takes no
    /// order about the full screen then.
    _isFullScreen: Cell<bool>,
    /// The state that the driver knows.
    _told: RefCell<LastTold<MacWindowState>>,
}

/// The probe as other threads hold it.
type Held = Arc<MainThreadBound<Probe>>;

/// The script world of the app.
fn AppWorld(thread: MainThreadMarker) -> Retained<WKContentWorld> {
    // SAFETY: WebKit gives the same world each time.
    unsafe { WKContentWorld::pageWorld(thread) }
}

/// The script world that the probe and the driver share, which the app cannot see.
pub(super) fn World(thread: MainThreadMarker) -> Retained<WKContentWorld> {
    // SAFETY: WebKit takes any name.
    unsafe { WKContentWorld::worldWithName(&NSString::from_str(Probing::World), thread) }
}

impl Probe {
    /// Follows the orders of the driver and the windows of the view from now on.
    pub(super) fn Start(view: Retained<WKWebView>, stream: UnixStream) -> Result<(), Box<dyn Error>> {
        let thread = view.mtm();
        let driver = Arc::new(Driver::New(stream.try_clone()?));
        let probe = Self {
            _driver: Arc::clone(&driver),
            _view: view,
            _menuCount: Cell::new(0),
            _isFullScreen: Cell::new(false),
            _told: RefCell::new(LastTold::New("State")),
        };
        let probe = Arc::new(MainThreadBound::new(probe, thread));

        // SAFETY: AppKit has the names from its start on.
        let (began, ended, entered, left) = unsafe {
            (
                NSMenuDidBeginTrackingNotification,
                NSMenuDidEndTrackingNotification,
                NSWindowDidEnterFullScreenNotification,
                NSWindowDidExitFullScreenNotification,
            )
        };

        Hear(&probe, began, |probe| probe._menuCount.update(|count| count + 1));
        Hear(&probe, ended, |probe| {
            probe._menuCount.update(|count| count.saturating_sub(1))
        });
        Hear(&probe, entered, |probe| probe._isFullScreen.set(true));
        Hear(&probe, left, |probe| probe._isFullScreen.set(false));
        let looking = Arc::clone(&probe);
        RepeatOnMain(move || looking.get_on_main(Self::Look));
        let beside = Arc::clone(&probe);
        Listen(
            stream,
            driver,
            move || Ok((Input::New(), InputWatch::Start()?)),
            move |tools, order| ObeyBeside(&beside, tools, order),
            move |order| {
                let probe = Arc::clone(&probe);
                DispatchQueue::main().exec_async(move || probe.get_on_main(|probe| probe.Obey(&order)));
            },
        );
        Ok(())
    }

    /// Tells the driver the state of the windows when it differs from the one told last.
    fn Look(&self) {
        let state = MacWindowState::Of(&self._view, self._menuCount.get(), self._isFullScreen.get());

        if let Some(state) = state {
            self._told.borrow_mut().Tell(&self._driver, state);
        }
    }

    /// Does what the order asks for, and answers.
    fn Obey(&self, order: &Order<ProbeOrder>) {
        let answer = match order.Kind {
            ProbeOrder::Evaluate => return self.Evaluate(order, &World(self._view.mtm())),
            ProbeOrder::EvaluateInApp => return self.Evaluate(order, &AppWorld(self._view.mtm())),
            ProbeOrder::BringToFront => {
                self.BringToFront();
                Nothing.to_owned()
            }
            ProbeOrder::TellPageProcess => {
                // SAFETY: WebKit declares the method with this type.
                let process: i32 = unsafe { msg_send![&*self._view, _webProcessIdentifier] };
                process.to_string()
            }
            // The thread that reads the orders does these.
            ProbeOrder::SendInput | ProbeOrder::Settle | ProbeOrder::TellKind => return,
        };
        self._driver.Answer(order.Number, Ok::<_, &str>(answer));
    }

    /// Brings the app to the front.
    fn BringToFront(&self) {
        let app = NSApplication::sharedApplication(self._view.mtm());
        // SAFETY: AppKit declares the method with this type. The one that follows it does not bring every app to the
        // front.
        let () = unsafe { msg_send![&app, activateIgnoringOtherApps: true] };

        if let Some(window) = self._view.window() {
            window.makeKeyAndOrderFront(None);
        }
    }

    /// Runs the script of the order as the body of an async function in the world of the page, and answers with the
    /// text that it gives, or null when it gives none.
    fn Evaluate(&self, order: &Order<ProbeOrder>, world: &WKContentWorld) {
        let (driver, number) = (Arc::clone(&self._driver), order.Number);
        let done = RcBlock::new(move |value: *mut AnyObject, failure: *mut NSError| {
            // SAFETY: WebKit hands over objects that live during the call, or null.
            let (value, failure) = unsafe { (value.as_ref(), failure.as_ref()) };
            let text = value
                .and_then(|value| value.downcast_ref::<NSString>())
                .map(NSString::to_string);
            driver.Answer(
                number,
                failure.map_or_else(
                    || Ok(text.unwrap_or_else(|| Nothing.to_owned())),
                    |failure| Err(ReasonOf(failure)),
                ),
            );
        });

        // SAFETY: The script takes no arguments, and the handler takes what WebKit gives.
        unsafe {
            self._view
                .callAsyncJavaScript_arguments_inFrame_inContentWorld_completionHandler(
                    &NSString::from_str(&order.Rest),
                    None,
                    None,
                    world,
                    Some(&done),
                );
        }
    }
}

/// Why the script failed. WebKit puts the message of the script into a field of its own.
fn ReasonOf(failure: &NSError) -> String {
    let message = failure
        .userInfo()
        .objectForKey(ns_string!("WKJavaScriptExceptionMessage"));
    let message = message.and_then(|message| message.downcast::<NSString>().ok());
    message.unwrap_or_else(|| failure.localizedDescription()).to_string()
}

/// Calls the action each time that the app gets the notification of the name.
fn Hear(probe: &Held, name: &NSNotificationName, action: fn(&Probe)) {
    let probe = Arc::clone(probe);
    let block = RcBlock::new(move |_: NonNull<NSNotification>| probe.get_on_main(action));

    // SAFETY: AppKit sends these notifications on the main thread. The observer stays as long as the app.
    unsafe {
        let center = NSNotificationCenter::defaultCenter();
        center.addObserverForName_object_queue_usingBlock(Some(name), None, None, &block);
    }
}

/// Does an order that has to go on while the main thread is busy. That thread answers the accessibility interface, so H
/// asks from here.
fn ObeyBeside(probe: &Held, (input, watch): &mut (Input, InputWatch), order: &Order<ProbeOrder>) -> Option<Answer> {
    let done = match order.Kind {
        ProbeOrder::SendInput => InputStep::ReadAll(&order.Rest).and_then(|steps| input.Send(&steps)),
        ProbeOrder::Settle => Settle(probe, input, watch),
        ProbeOrder::TellKind => return Some(KindAt(&order.Rest)),
        ProbeOrder::Evaluate | ProbeOrder::EvaluateInApp | ProbeOrder::BringToFront | ProbeOrder::TellPageProcess => {
            return None;
        }
    };
    Some(done.map(|()| Nothing.to_owned()))
}

/// Returns once the app took all input before this call and handled it on its main thread, a window that the pointer
/// could have moved rests, and the driver knows the state. Gives an error when that takes too long.
///
/// During the drag of a file, nothing tells when the app heard of the last move. It then has the time in which the
/// window rests.
fn Settle(probe: &Held, input: &mut Input, watch: &InputWatch) -> Result<(), Box<dyn Error>> {
    if input.IsOpen() {
        watch.WaitFor(input)?;
        input.Close();
    }

    if input.IsDrag() {
        // The window server moves a dragged window by itself, and the app learns of that later.
        WaitForRest(|| {
            Repeat(_moveLimit, || {
                let places = Ask(probe, |probe| probe._view.window().map(|window| PlacesOf(&window)))?;
                let isSame = places.is_none_or(|[server, app]| server == app);
                isSame
                    .then_some(places)
                    .ok_or_else(|| format!("The window server and the app have the window at {places:?}.").into())
            })
        })?;
        input.NoteRest();
    }

    Ask(probe, Probe::Look)
}

/// The answer of the main thread, which first handles what it took before. Gives an error when that takes too long.
fn Ask<Value: Send + 'static>(
    probe: &Held,
    question: impl FnOnce(&Probe) -> Value + Send + 'static,
) -> Result<Value, Box<dyn Error>> {
    let (sender, answer) = channel();
    let probe = Arc::clone(probe);
    // Nobody waits for an answer after the limit.
    DispatchQueue::main().exec_async(move || sender.send(probe.get_on_main(question)).unwrap_or_default());
    let answer = answer.recv_timeout(_askLimit);
    Ok(answer
        .map_err(|failure| format!("The main thread of the app did not answer within {_askLimit:?}: {failure}"))?)
}

/// The kind of the control at the point of the screen. The accessibility interface alone knows the buttons that macOS
/// shows over a window in full screen. A program can leave it without an answer for a moment.
fn KindAt(point: &str) -> Answer {
    let (left, top) = ReadPoint(point)?;
    let kind = Repeat(_kindLimit, || {
        Control::At(left, top)?.map_or(Ok(None), |control| control.Text("AXSubrole"))
    })?;
    Ok(kind.unwrap_or_else(|| "none".to_owned()))
}