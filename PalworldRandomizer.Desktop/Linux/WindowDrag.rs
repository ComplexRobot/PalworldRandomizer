//! The drags of the window on Linux.

use gtk::gdk::ffi::GDK_CURRENT_TIME;
use gtk::gdk::{BUTTON_PRIMARY, ModifierType};
use gtk::prelude::*;
use tauri::Window;

/// Where on the screen the pointer is, if the left button is down at this moment. The display knows of a release before
/// the app gets its event. A drag without a pressed button would make xfwm4 take the next click and all keys.
pub(crate) fn PressedAt(window: &impl IsA<gtk::Widget>) -> Option<(i32, i32)> {
    let surface = window.window()?;
    let pointer = surface.display().default_seat()?.pointer()?;
    let (_, left, top) = pointer.position();
    let (_, _, _, held) = surface.device_position(&pointer);
    held.contains(ModifierType::BUTTON1_MASK).then_some((left, top))
}

/// Has the window manager move the window with the pointer if the left button is down, and returns whether it is. The
/// window manager counts the distance from the place of the pointer that it gets here, so the pressed place of a window
/// that is not maximized first goes there. Tauri would send the requests later, after GTK may have seen the release.
pub(crate) fn Start(window: &Window, across: f64, down: f64) -> tauri::Result<bool> {
    let window = window.gtk_window()?;
    let pointer = PressedAt(&window);

    if let Some((left, top)) = pointer {
        if !window.is_maximized() {
            let right = (across * f64::from(window.allocated_width())).round() as i32;
            let below = (down * f64::from(window.allocated_height())).round() as i32;
            window.move_(left - right, top - below);
        }

        window.begin_move_drag(BUTTON_PRIMARY as i32, left, top, GDK_CURRENT_TIME as u32);
    }

    Ok(pointer.is_some())
}