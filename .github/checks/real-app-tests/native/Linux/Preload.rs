//! The functions that stand before those of GTK and WebKitGTK with the same names, because LD_PRELOAD loads this
//! library before theirs. They start the probe in the app.

use crate::Linux::Probe::Probe;
use gtk::ffi::GtkDialog;
use gtk::gdk::Display;
use gtk::glib::thread_guard::ThreadGuard;
use gtk::glib::translate::from_glib_none;
use gtk::prelude::*;
use libc::{RTLD_NEXT, dlsym};
use std::env::{remove_var, var_os};
use std::error::Error;
use std::ffi::{CStr, c_char, c_int, c_void};
use std::mem::transmute_copy;
use std::ptr::NonNull;
use std::sync::Arc;
use webkit2gtk::WebView;
use webkit2gtk::ffi::{WebKitURIRequest, WebKitWebView};

/// The probe as the display of GTK holds it. The display lives as long as the app, and only the main thread uses it.
type Held = Arc<ThreadGuard<Probe>>;

/// The name by which the display holds the probe.
const _key: &str = "probe";

/// Has the system call the function when it loads the library.
#[used]
#[unsafe(link_section = ".init_array")]
static _start: extern "C" fn() = KeepOutOfChildren;

/// Keeps the probe out of the programs that the app starts.
extern "C" fn KeepOutOfChildren() {
    // SAFETY: The system loads the library before the app has a second thread.
    unsafe {
        remove_var("LD_PRELOAD");
    }
}

/// Attaches the probe to the view that gets the address.
#[unsafe(export_name = "webkit_web_view_load_uri")]
unsafe extern "C" fn LoadAddress(view: *mut WebKitWebView, address: *const c_char) {
    type Next = unsafe extern "C" fn(*mut WebKitWebView, *const c_char);

    // SAFETY: The app hands over a view that lives, and the type is that of the function with the name.
    unsafe {
        Attach(from_glib_none(view));
        Following::<Next>(c"webkit_web_view_load_uri")(view, address);
    }
}

/// Attaches the probe to the view that gets the request.
#[unsafe(export_name = "webkit_web_view_load_request")]
unsafe extern "C" fn LoadRequest(view: *mut WebKitWebView, request: *mut WebKitURIRequest) {
    type Next = unsafe extern "C" fn(*mut WebKitWebView, *mut WebKitURIRequest);

    // SAFETY: The app hands over a view that lives, and the type is that of the function with the name.
    unsafe {
        Attach(from_glib_none(view));
        Following::<Next>(c"webkit_web_view_load_request")(view, request);
    }
}

/// Starts the probe for the message of an app that cannot start, which comes before any web view.
#[unsafe(export_name = "gtk_dialog_run")]
unsafe extern "C" fn RunDialog(dialog: *mut GtkDialog) -> c_int {
    type Next = unsafe extern "C" fn(*mut GtkDialog) -> c_int;

    if let Err(failure) = Provide() {
        eprintln!("The probe does not work: {failure}");
    }

    // SAFETY: The type is that of the function with the name, and the app hands over what it takes.
    unsafe { Following::<Next>(c"gtk_dialog_run")(dialog) }
}

/// The function of the name in the library behind this one. Its type has to be a pointer to a function with the types
/// of that one.
unsafe fn Following<Function>(name: &CStr) -> Function {
    // SAFETY: The caller names the type. GTK and WebKitGTK have each of these functions, because the app calls it.
    unsafe {
        let found: *mut c_void = dlsym(RTLD_NEXT, name.as_ptr());
        transmute_copy(&found)
    }
}

/// Hands the view to the probe.
fn Attach(view: WebView) {
    let attached = Provide().and_then(|probe| probe.map_or(Ok(()), |probe| probe.get_ref().Attach(view)));

    if let Err(failure) = attached {
        eprintln!("The probe does not work: {failure}");
    }
}

/// The probe, which starts at the first call, or none without a driver.
fn Provide() -> Result<Option<Held>, Box<dyn Error>> {
    let Some(socket) = var_os("PROBE_SOCKET") else {
        return Ok(None);
    };
    gtk::init()?;
    let display = Display::default().ok_or("GTK has no display.")?;
    // SAFETY: Only the code below puts a value there, and it has this type.
    let held = unsafe { display.data::<Held>(_key).map(|held| NonNull::as_ref(&held).clone()) };

    if held.is_some() {
        return Ok(held);
    }

    let probe = Probe::Start(&socket)?;

    // SAFETY: Nothing reads the value with another type.
    unsafe {
        display.set_data(_key, Arc::clone(&probe));
    }

    Ok(Some(probe))
}