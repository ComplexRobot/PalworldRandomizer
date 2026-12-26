//! The edges of the window on Linux. Tauri adds its own only to a web view that opens together with its window.

use crate::Linux::WindowDrag;
use gtk::gdk::{BUTTON_PRIMARY, EventButton, EventType, WindowEdge};
use gtk::glib::Propagation;
use gtk::prelude::*;
use tauri::Webview;

/// How far from the side of the window a press resizes it. The page shows the cursors for it over the same strips.
const _edgeWidth: f64 = 5.0;

/// Has the window manager resize the window from each press of the left button on an edge of the page, unless it is up
/// by then. The page learns nothing of the press, nor of the extra event that GTK sends for a double-click. A maximized
/// window has no edges.
pub(crate) fn Watch(page: &Webview) -> tauri::Result<()> {
    page.with_webview(|view| {
        view.inner().connect_button_press_event(|view, press| {
            let window = view.toplevel().and_then(|top| top.downcast::<gtk::Window>().ok());

            match (window, EdgeAt(view, press)) {
                (Some(window), Some(edge)) if press.button() == BUTTON_PRIMARY && !window.is_maximized() => {
                    let (left, top) = press.root();

                    if press.event_type() == EventType::ButtonPress && WindowDrag::PressedAt(&window).is_some() {
                        window.begin_resize_drag(edge, BUTTON_PRIMARY as i32, left as i32, top as i32, press.time());
                    }

                    Propagation::Stop
                }
                _ => Propagation::Proceed,
            }
        });
    })
}

/// The edge or corner of the view at which the press is, if it is at one.
fn EdgeAt(view: &impl IsA<gtk::Widget>, press: &EventButton) -> Option<WindowEdge> {
    let (left, top) = press.position();
    let isRight = left >= f64::from(view.allocated_width()) - _edgeWidth;
    let isBottom = top >= f64::from(view.allocated_height()) - _edgeWidth;

    match (left < _edgeWidth, top < _edgeWidth, isRight, isBottom) {
        (true, true, _, _) => Some(WindowEdge::NorthWest),
        (_, true, true, _) => Some(WindowEdge::NorthEast),
        (true, _, _, true) => Some(WindowEdge::SouthWest),
        (_, _, true, true) => Some(WindowEdge::SouthEast),
        (true, _, _, _) => Some(WindowEdge::West),
        (_, true, _, _) => Some(WindowEdge::North),
        (_, _, true, _) => Some(WindowEdge::East),
        (_, _, _, true) => Some(WindowEdge::South),
        _ => None,
    }
}