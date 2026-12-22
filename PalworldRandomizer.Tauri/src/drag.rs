//! Drags of the window on Linux. Tauri's own calls start a drag where the pointer is when the page's message arrives,
//! which loses the way it went since the press, and leave WebKitGTK waiting for a release that the window manager took,
//! so that it takes the next press for a second button.
use gtk::{gdk, glib::Propagation, prelude::*};
use std::{cell::RefCell, time::Instant};
use tauri::Window;
use webkit2gtk::WebView;

thread_local! {
    /// The last press on the page and its time.
    static PRESS: RefCell<Option<(gdk::EventButton, Instant)>> = const { RefCell::new(None) };
}

/// Remembers each press on the page.
pub fn watch(page: &WebView) {
    page.connect_button_press_event(|_, press| {
        println!("Press at {:?}", press.root());
        PRESS.set(Some((press.clone(), Instant::now())));
        Propagation::Proceed
    });
}

/// Has the window manager move the window, or resize it at the edge, from where the last press was, and tells the page
/// that the button is released.
pub fn start(window: &Window, page: &WebView, edge: Option<gdk::WindowEdge>) -> tauri::Result<()> {
    let window = window.gtk_window()?;
    if let Some((mut event, pressed)) = PRESS.take() {
        println!("Drag to {edge:?} {} ms after its press", pressed.elapsed().as_millis());
        let (left, top) = (event.root().0 as i32, event.root().1 as i32);
        match edge {
            Some(edge) => window.begin_resize_drag(edge, 1, left, top, event.time()),
            None => window.begin_move_drag(1, left, top, event.time()),
        }
        event.as_mut().type_ = gdk::ffi::GDK_BUTTON_RELEASE;
        page.event(&event);
    }
    Ok(())
}
