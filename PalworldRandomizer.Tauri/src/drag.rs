//! Drags of the window on Linux. Tauri's own calls start a drag where the pointer is when the page's message arrives,
//! which loses the way it went since the press, and leave WebKitGTK waiting for a release that the window manager took,
//! so that it takes the next press for a second button.
use gtk::{gdk, glib::Propagation, prelude::*};
use std::cell::RefCell;
use tauri::Window;
use webkit2gtk::WebView;

thread_local! {
    /// The last press on the page.
    static PRESS: RefCell<Option<gdk::EventButton>> = const { RefCell::new(None) };
}

/// How far from an edge of the window a press resizes it.
const BORDER: f64 = 5.0;

/// Resizes the window for a press at its edge, of which the page learns nothing, and remembers each other one.
pub fn watch(page: &WebView) {
    page.connect_button_press_event(|page, press| {
        let window = page.toplevel().and_then(|top| top.downcast::<gtk::Window>().ok());
        match (window, edge_at(page, press)) {
            (Some(window), Some(edge))
                if press.button() == 1 && !window.is_maximized() && !crate::fault("page-edges") =>
            {
                window.begin_resize_drag(edge, 1, press.root().0 as i32, press.root().1 as i32, press.time());
                Propagation::Stop
            }
            _ => {
                PRESS.set(Some(press.clone()));
                Propagation::Proceed
            }
        }
    });
}

/// The edge or corner of the window at which the press is.
fn edge_at(page: &WebView, press: &gdk::EventButton) -> Option<gdk::WindowEdge> {
    use gdk::WindowEdge::*;
    let side = |place: f64, size: i32| (place >= f64::from(size) - BORDER) as i8 - (place < BORDER) as i8;
    let (left, top) = press.position();
    match (side(left, page.allocated_width()), side(top, page.allocated_height())) {
        (-1, -1) => Some(NorthWest),
        (0, -1) => Some(North),
        (1, -1) => Some(NorthEast),
        (-1, 0) => Some(West),
        (1, 0) => Some(East),
        (-1, 1) => Some(SouthWest),
        (0, 1) => Some(South),
        (1, 1) => Some(SouthEast),
        _ => None,
    }
}

/// Has the window manager move the window, or resize it at the edge, from where the last press was, and tells the page
/// that the button is released.
pub fn start(window: &Window, page: &WebView, edge: Option<gdk::WindowEdge>) -> tauri::Result<()> {
    let window = window.gtk_window()?;
    if let Some(mut event) = PRESS.take() {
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
