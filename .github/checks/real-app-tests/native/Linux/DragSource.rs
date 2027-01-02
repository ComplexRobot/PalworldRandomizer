//! The window of another program on Linux, from which the driver drags a file or a text. It takes an order of
//! `DragOffer` on each line, also during a drag, which then ends without an effect, and tells the words of
//! `SourceWord`.

use crate::DragOffer::DragOffer;
use crate::Linux::WindowManager::{ManagerSelection, WindowManager};
use crate::Linux::XServer::XServer;
use crate::SourceWord::SourceWord;
use gdkx11::X11Window;
use gtk::ffi::gtk_widget_get_type;
use gtk::gdk::{Atom, DragAction, DragContext, ModifierType};
use gtk::glib::ffi::{GFALSE, GTRUE, gboolean, gpointer};
use gtk::glib::gobject_ffi::{
    GSignalInvocationHint, GValue, g_signal_add_emission_hook, g_signal_lookup, g_value_get_object,
};
use gtk::glib::thread_guard::ThreadGuard;
use gtk::glib::translate::from_glib_none;
use gtk::glib::{BoolError, Propagation, idle_add_local_once, idle_add_once};
use gtk::prelude::*;
use gtk::{Widget, Window, WindowType, selection_convert};
use std::cell::RefCell;
use std::error::Error;
use std::ffi::c_uint;
use std::io::{self, stdin};
use std::ptr::null_mut;
use std::rc::Rc;
use std::sync::Arc;
use std::thread;
use x11rb::CURRENT_TIME;

/// The window with its offer.
struct Source {
    /// The window, which has no frame, so that no window manager places it.
    _window: Window,
    /// What a drag holds, or none while the window is hidden.
    _offer: RefCell<Option<DragOffer>>,
    /// The drag that goes on and that no later order ended.
    _drag: RefCell<Option<DragContext>>,
    /// The connection for the questions to the window manager.
    _server: XServer,
    /// The window manager.
    _manager: RefCell<WindowManager>,
}

/// Shows and hides the window as the driver says, until it ends.
pub fn Run() -> Result<(), Box<dyn Error>> {
    gtk::init()?;
    let source = Arc::new(ThreadGuard::new(Source::New()?));
    StopWaiting()?;
    let listening = Arc::clone(&source);
    thread::spawn(move || {
        if let Err(failure) = Listen(&listening) {
            SourceWord::Report(&failure);
        }

        idle_add_once(move || {
            drop(listening);
            gtk::main_quit();
        });
    });
    gtk::main();
    Ok(())
}

/// Hands the orders to the main thread, on which alone GTK runs.
fn Listen(source: &Arc<ThreadGuard<Rc<Source>>>) -> io::Result<()> {
    stdin().lines().try_for_each(|line| {
        let line = line?;
        let source = Arc::clone(source);
        idle_add_once(move || source.get_ref().Obey(&line));
        Ok(())
    })
}

impl Source {
    /// Makes the window, whose drags copy.
    fn New() -> Result<Rc<Self>, Box<dyn Error>> {
        let server = XServer::Open()?;
        let source = Rc::new(Self {
            _window: Window::new(WindowType::Popup),
            _offer: RefCell::default(),
            _drag: RefCell::default(),
            _manager: RefCell::new(WindowManager::New(&server)?),
            _server: server,
        });
        let window = &source._window;
        window.drag_source_set(ModifierType::BUTTON1_MASK, &[], DragAction::COPY);
        let own = Rc::clone(&source);
        window.connect_map_event(move |_, _| {
            own.TellReady();
            Propagation::Proceed
        });
        let own = Rc::clone(&source);
        window.connect_drag_begin(move |window, drag| {
            own._drag.replace(Some(drag.clone()));
            AskManager(window.clone());
        });
        let own = Rc::clone(&source);
        window.connect_selection_received(move |_, data, _| {
            // The answer can come after an order that ended the drag.
            if data.length() > 0_i32 && own._drag.borrow().is_some() {
                SourceWord::TakenOver.Say();
            }
        });
        let own = Rc::clone(&source);
        window.connect_drag_data_get(move |_, _, data, _, _| match &*own._offer.borrow() {
            Some(offer) if offer.IsText => {
                data.set_text(&offer.Value);
            }
            Some(offer) => {
                data.set_uris(&[&offer.Value]);
            }
            None => (),
        });
        // GTK would show the picture of a failed drag flying back for half a second, and break a drag that starts then.
        window.connect_drag_failed(|_, _, _| Propagation::Stop);
        let own = Rc::clone(&source);
        window.connect_drag_end(move |_, _| {
            // A drag that an order ended tells nothing, and that order goes on now.
            if own._drag.take().is_some() {
                SourceWord::Ended.Say();
            } else {
                own.Place();
            }
        });
        Ok(source)
    }

    /// Says that the window is ready once the window manager knows that it shows, or reports why that failed. Mutter
    /// hands each press to a window that it knows.
    fn TellReady(&self) {
        let met = self._manager.borrow_mut().Meet(&self._server);

        match met {
            Ok(()) => SourceWord::Ready.Say(),
            Err(failure) => SourceWord::Report(&failure),
        }
    }

    /// Shows the window with the offer of the line, or hides it. A drag that still goes on ends first.
    fn Obey(&self, line: &str) {
        let offer = match DragOffer::ReadOrder(line) {
            Ok(offer) => offer,
            Err(failure) => return SourceWord::Report(&failure),
        };
        self._offer.replace(offer);

        match self._drag.take() {
            Some(drag) => drag.drag_cancel(),
            None => self.Place(),
        }
    }

    /// Hides the window, and shows it again when it has an offer. Only a window that was hidden tells that it shows.
    fn Place(&self) {
        self._window.hide();
        let offer = self._offer.borrow();
        let Some(offer) = &*offer else {
            return SourceWord::Hidden.Say();
        };
        self._window.drag_source_set_target_list(None);

        if offer.IsText {
            self._window.drag_source_add_text_targets();
        } else {
            self._window.drag_source_add_uri_targets();
        }

        self._window.move_(offer.Left, offer.Top);
        self._window.resize(offer.Size, offer.Size);
        self._window.show_all();
    }
}

/// Asks the window manager for a selection of its own, once GTK has told of the drag. It takes a drag over when it
/// hears of the drag, and the X server hands it its events in their order, so its answer comes after that.
fn AskManager(window: Window) {
    idle_add_local_once(move || {
        let (selection, target) = (Atom::intern(ManagerSelection), Atom::intern("TIMESTAMP"));
        selection_convert(&window, &selection, &target, CURRENT_TIME);
    });
}

/// Has no window wait for the report of Mutter that it drew a frame. Mutter can miss the first frame of a new window,
/// and then the report and with it the drag never comes. GTK makes the picture of a drag in a window of its own, so
/// this looks at every window. The class of the signal exists from the first window on.
fn StopWaiting() -> Result<(), BoolError> {
    // SAFETY: The hook takes what GLib hands to each hook, and needs no data.
    let hook = unsafe {
        let signal = g_signal_lookup(c"realize".as_ptr(), gtk_widget_get_type());
        g_signal_add_emission_hook(signal, 0, Some(StopWaitingFor), null_mut(), None)
    };

    if hook == 0 {
        return Err(gtk::glib::bool_error!("GLib does not tell of new windows."));
    }

    Ok(())
}

/// Has the window of the widget, which is the first value, not wait.
unsafe extern "C" fn StopWaitingFor(
    _: *mut GSignalInvocationHint,
    count: c_uint,
    values: *const GValue,
    _: gpointer,
) -> gboolean {
    if count == 0 {
        return GFALSE;
    }

    // SAFETY: GLib hands over as many values as the count says, and the first one holds the widget of the signal.
    let widget: Option<Widget> = unsafe { from_glib_none(g_value_get_object(values).cast()) };
    let window = widget.and_then(|widget| widget.window());

    if let Some(window) = window.and_then(|window| window.downcast::<X11Window>().ok()) {
        window.set_frame_sync_enabled(false);
    }

    GTRUE
}