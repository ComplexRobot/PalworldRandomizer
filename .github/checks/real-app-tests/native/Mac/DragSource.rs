//! The window of another program on macOS, from which the driver drags a file or a text. It takes an order of
//! `DragOffer` on each line, also during a drag, which then ends without an effect, and tells the words of
//! `SourceWord`. An order that comes before the word of the last one takes its place.

use crate::Clock::LookPause;
use crate::DragOffer::DragOffer;
use crate::InputStep::InputStep;
use crate::Mac::Input::Input;
use crate::Mac::MacWindowState::{IsOnScreen, PlacesOf};
use crate::SourceWord::SourceWord;
use block2::RcBlock;
use dispatch2::{MainThreadBound, run_on_main};
use objc2::rc::Retained;
use objc2::runtime::{Bool, ProtocolObject};
use objc2::{AnyThread as _, DefinedClass as _, MainThreadMarker, MainThreadOnly, define_class, msg_send};
use objc2_app_kit::{
    NSApplication, NSApplicationActivationPolicy, NSBackingStoreType, NSColor, NSDragOperation, NSDraggingContext,
    NSDraggingItem, NSDraggingSession, NSDraggingSource, NSEvent, NSFloatingWindowLevel, NSImage, NSPanel,
    NSPasteboardWriting, NSRectFill, NSScreen, NSView, NSWindowOcclusionState, NSWindowStyleMask,
};
use objc2_foundation::{
    NSArray, NSObjectProtocol, NSPoint, NSRect, NSRunLoop, NSRunLoopCommonModes, NSSize, NSString, NSTimer, NSURL,
};
use std::cell::{Cell, RefCell};
use std::error::Error;
use std::io::{self, stdin};
use std::ptr::NonNull;
use std::sync::Arc;
use std::thread;

/// The side of the picture that goes along with the pointer.
const _pictureSize: f64 = 16.0;

/// The key Escape, which ends a drag without an effect.
const _escape: u32 = 53;

/// What the window does.
#[derive(Default)]
struct SourceState {
    /// What a drag holds, or none while the window is hidden.
    pub Offer: RefCell<Option<DragOffer>>,
    /// Whether the driver still has to learn that the window shows, or that it is hidden.
    pub IsAwaited: Cell<bool>,
    /// Whether a drag goes on.
    pub IsDragging: Cell<bool>,
    /// Whether an order came during the drag, which waits for its end.
    pub IsStopped: Cell<bool>,
}

define_class!(
    /// What the window shows, which starts a drag at each press.
    // SAFETY: NSView asks nothing of a class that takes over these methods, and this one has no Drop.
    #[unsafe(super(NSView))]
    #[thread_kind = MainThreadOnly]
    #[name = "SourceView"]
    #[ivars = SourceState]
    struct SourceView;

    impl SourceView {
        /// Takes the press that comes while another program is in front.
        #[unsafe(method(acceptsFirstMouse:))]
        fn AcceptsFirstMouse(&self, _: Option<&NSEvent>) -> bool {
            true
        }

        /// Starts a drag of the offer.
        #[unsafe(method(mouseDown:))]
        fn MouseDown(&self, event: &NSEvent) {
            if let Err(failure) = self.Drag(event) {
                SourceWord::Report(&failure);
            }
        }
    }

    // SAFETY: The protocol asks for nothing.
    unsafe impl NSObjectProtocol for SourceView {}

    // SAFETY: The methods have the types of the protocol.
    unsafe impl NSDraggingSource for SourceView {
        /// Lets each drag copy.
        #[unsafe(method(draggingSession:sourceOperationMaskForDraggingContext:))]
        fn OperationOf(&self, _: &NSDraggingSession, _: NSDraggingContext) -> NSDragOperation {
            NSDragOperation::Copy
        }

        /// Tells the driver of the end of a drag, or does what an order during the drag asked for.
        #[unsafe(method(draggingSession:endedAtPoint:operation:))]
        fn DragEnded(&self, _: &NSDraggingSession, _: NSPoint, _: NSDragOperation) {
            let state = self.ivars();
            state.IsDragging.set(false);

            if state.IsStopped.take() {
                self.Place();
            } else {
                SourceWord::Ended.Say();
            }
        }
    }
);

impl SourceView {
    /// Makes the view.
    fn New(thread: MainThreadMarker) -> Retained<Self> {
        let view = Self::alloc(thread).set_ivars(SourceState::default());

        // SAFETY: NSView has this method with this type.
        unsafe { msg_send![super(view), init] }
    }

    /// Tells the driver once that the window server did the last order. A press before that goes to the window behind.
    fn Look(&self) {
        let state = self.ivars();
        let Some(window) = self.window().filter(|_| state.IsAwaited.get()) else {
            return;
        };
        let isShown = IsOnScreen(&window);
        let (isDone, word) = if state.Offer.borrow().is_some() {
            let isFree = window.occlusionState().contains(NSWindowOcclusionState::Visible);
            let [server, own] = PlacesOf(&window);
            (isShown && isFree && server == own, SourceWord::Ready)
        } else {
            (!isShown, SourceWord::Hidden)
        };

        if isDone {
            state.IsAwaited.set(false);
            word.Say();
        }
    }

    /// Shows the window with the offer of the line, or hides it. A drag that still goes on ends first.
    fn Obey(&self, line: &str) -> Result<(), Box<dyn Error>> {
        let state = self.ivars();
        state.Offer.replace(DragOffer::ReadOrder(line)?);

        if !state.IsDragging.get() {
            self.Place();
            return Ok(());
        }

        state.IsStopped.set(true);
        Input::New().Send(&[InputStep::Key(_escape, true), InputStep::Key(_escape, false)])
    }

    /// Shows the window when it has an offer, and hides it otherwise.
    fn Place(&self) {
        let state = self.ivars();
        let (offer, window) = (state.Offer.borrow(), self.window());
        let screen = NSScreen::screens(self.mtm()).firstObject();
        let Some((window, screen)) = window.zip(screen) else {
            return SourceWord::Report(&"It has no screen.");
        };
        state.IsAwaited.set(true);
        let Some(offer) = &*offer else {
            return window.orderOut(None);
        };
        let (left, top, size) = (offer.Left.into(), f64::from(offer.Top), f64::from(offer.Size));
        // The driver counts from the top of the screen, and AppKit from its bottom.
        let corner = NSPoint::new(left, screen.frame().size.height - top - size);
        window.setFrame_display(NSRect::new(corner, NSSize::new(size, size)), true);
        window.orderFrontRegardless();
    }

    /// Starts a drag of the offer at the press.
    fn Drag(&self, event: &NSEvent) -> Result<(), Box<dyn Error>> {
        let state = self.ivars();
        let offer = state.Offer.borrow();
        let offer = offer.as_ref().ok_or("The hidden window got a press.")?;
        let value = NSString::from_str(&offer.Value);
        let writer: Retained<ProtocolObject<dyn NSPasteboardWriting>> = if offer.IsText {
            ProtocolObject::from_retained(value)
        } else {
            let address = NSURL::URLWithString(&value);
            ProtocolObject::from_retained(address.ok_or_else(|| format!("{} is no address.", offer.Value))?)
        };
        let item = NSDraggingItem::initWithPasteboardWriter(NSDraggingItem::alloc(), &writer);
        let place = NSRect::new(event.locationInWindow(), NSSize::new(_pictureSize, _pictureSize));

        // SAFETY: The method takes a picture as what the pointer carries.
        unsafe {
            item.setDraggingFrame_contents(place, Some(&DrawPicture()));
        }

        let items = NSArray::from_retained_slice(&[item]);
        let source = ProtocolObject::from_ref(self);
        let session = self.beginDraggingSessionWithItems_event_source(&items, event, source);
        session.setAnimatesToStartingPositionsOnCancelOrFail(false);
        state.IsDragging.set(true);
        Ok(())
    }
}

/// The picture of what is dragged. A picture of the system would come from its service for icons, which can hang on a
/// Mac of GitHub.
fn DrawPicture() -> Retained<NSImage> {
    let draw = RcBlock::new(|place| {
        NSColor::systemOrangeColor().setFill();
        NSRectFill(place);
        Bool::YES
    });
    NSImage::imageWithSize_flipped_drawingHandler(NSSize::new(_pictureSize, _pictureSize), false, &draw)
}

/// Shows and hides the window as the driver says, until it ends.
pub fn Run() -> Result<(), Box<dyn Error>> {
    let thread = MainThreadMarker::new().ok_or("AppKit runs only on the main thread.")?;
    let app = NSApplication::sharedApplication(thread);
    app.setActivationPolicy(NSApplicationActivationPolicy::Accessory);
    let window = Arc::new(MainThreadBound::new(MakeWindow(thread), thread));
    let looking = Arc::clone(&window);
    let look = RcBlock::new(move |_: NonNull<NSTimer>| looking.get_on_main(|(_, view)| view.Look()));

    // SAFETY: The block stays on the main thread, whose loop alone gets the timer.
    unsafe {
        let timer = NSTimer::timerWithTimeInterval_repeats_block(LookPause.as_secs_f64(), true, &look);
        NSRunLoop::mainRunLoop().addTimer_forMode(&timer, NSRunLoopCommonModes);
    }

    thread::spawn(move || {
        let taken = stdin().lines().try_for_each(|line| {
            let line = line?;
            window.get_on_main(|(_, view)| {
                if let Err(failure) = view.Obey(&line) {
                    SourceWord::Report(&failure);
                }
            });
            io::Result::Ok(())
        });

        if let Err(failure) = taken {
            SourceWord::Report(&failure);
        }

        run_on_main(|thread| NSApplication::sharedApplication(thread).terminate(None));
    });
    app.run();
    Ok(())
}

/// Makes the window, which stays hidden. It never takes the keys from the app under test.
fn MakeWindow(thread: MainThreadMarker) -> (Retained<NSPanel>, Retained<SourceView>) {
    let window = NSPanel::initWithContentRect_styleMask_backing_defer(
        NSPanel::alloc(thread),
        NSRect::ZERO,
        NSWindowStyleMask::Borderless | NSWindowStyleMask::NonactivatingPanel,
        NSBackingStoreType::Buffered,
        false,
    );
    let view = SourceView::New(thread);
    window.setContentView(Some(&view));
    window.setLevel(NSFloatingWindowLevel);
    window.setHidesOnDeactivate(false);
    (window, view)
}