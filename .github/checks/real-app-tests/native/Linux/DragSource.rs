//! The window of another program on Linux, from which the driver drags a file or a text. It takes an order on each
//! line, "show" with an offer of `DragOffer` and "hide". It tells when the window shows, "ready", when the window
//! manager took over a drag, "taken-over", and when a drag ended, "ended".

use crate::DragOffer::DragOffer;
use gdkx11::X11Window;
use gtk::ffi::gtk_widget_get_type;
use gtk::gdk::{Atom, DragAction, ModifierType};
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

/// The window with its offer.
struct Source {
    /// The window, which has no frame, so that no window manager places it.
    _window: Window,
    /// What a drag holds.
    _offer: Rc<RefCell<DragOffer>>,
}

/// Shows and hides the window as the driver says, until it ends.
pub fn Run() -> Result<(), Box<dyn Error>> {
    gtk::init()?;
    let source = Arc::new(ThreadGuard::new(Source::New()));
    StopWaiting()?;
    let listening = Arc::clone(&source);
    thread::spawn(move || {
        if let Err(failure) = Listen(&listening) {
            eprintln!("The window of the drags takes no more orders: {failure}");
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
fn Listen(source: &Arc<ThreadGuard<Source>>) -> io::Result<()> {
    for line in stdin().lines() {
        let line = line?;
        let source = Arc::clone(source);
        idle_add_once(move || source.get_ref().Obey(&line));
    }

    Ok(())
}

impl Source {
    /// Makes the window, whose drags copy.
    fn New() -> Self {
        let window = Window::new(WindowType::Popup);
        let offer = Rc::new(RefCell::new(DragOffer::default()));
        let dragged = Rc::clone(&offer);
        window.drag_source_set(ModifierType::BUTTON1_MASK, &[], DragAction::COPY);
        window.connect_map_event(|_, _| {
            println!("ready");
            Propagation::Proceed
        });
        window.connect_drag_data_get(move |_, _, data, _, _| {
            let offer = dragged.borrow();

            if offer.IsText {
                data.set_text(&offer.Value);
            } else {
                data.set_uris(&[&offer.Value]);
            }
        });
        window.connect_drag_begin(|window, _| AskManager(window.clone()));
        window.connect_selection_received(|_, data, _| {
            if data.length() > 0_i32 {
                println!("taken-over");
            }
        });
        window.connect_drag_end(|_, _| println!("ended"));
        Self {
            _window: window,
            _offer: offer,
        }
    }

    /// Shows the window with the offer of the line, or hides it.
    fn Obey(&self, line: &str) {
        let Some(offer) = line.strip_prefix("show ").and_then(DragOffer::Read) else {
            return self._window.hide();
        };
        self._window.drag_source_set_target_list(None);

        if offer.IsText {
            self._window.drag_source_add_text_targets();
        } else {
            self._window.drag_source_add_uri_targets();
        }

        self._window.move_(offer.Left, offer.Top);
        self._window.resize(offer.Size, offer.Size);
        self._offer.replace(offer);
        self._window.show_all();
    }
}

/// Asks the window manager for a selection of its own, once GTK has told of the drag. It takes a drag over when it
/// hears of the drag, and the X server hands it its events in their order, so its answer comes after that.
fn AskManager(window: Window) {
    idle_add_local_once(move || {
        selection_convert(&window, &Atom::intern("WM_S0"), &Atom::intern("TIMESTAMP"), 0);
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