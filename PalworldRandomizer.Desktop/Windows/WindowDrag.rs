//! The drag of the window on Windows.

use tauri::{PhysicalPosition, Window};
use winsafe::co::{SM, VK};
use winsafe::{GetAsyncKeyState, GetSystemMetrics};

/// Whether the left button is down at this moment. GetAsyncKeyState knows the buttons by their place on the mouse, so
/// it is asked for the right one when the user swapped them.
fn IsButtonDown() -> bool {
    let isSwapped = GetSystemMetrics(SM::SWAPBUTTON) != 0_i32;
    GetAsyncKeyState(if isSwapped { VK::RBUTTON } else { VK::LBUTTON })
}

/// Has Windows move the window with the pointer if the left button is down, and returns whether it is. After a start
/// without a pressed button, Tauri would start no later drag (tauri-apps/tao#1470). Windows counts the distance from
/// where the pointer is when it takes over, so the pressed place of a window that is not maximized first goes there.
/// That takes long enough for a release, after which the window goes back.
pub(crate) fn Start(window: &Window, across: f64, down: f64) -> tauri::Result<bool> {
    if !IsButtonDown() {
        return Ok(false);
    }

    if !window.is_maximized()? {
        let place = window.outer_position()?;
        let size = window.inner_size()?;
        let pointer = window.cursor_position()?;
        window.set_position(PhysicalPosition::new(
            pointer.x - across * f64::from(size.width),
            pointer.y - down * f64::from(size.height),
        ))?;

        if !IsButtonDown() {
            window.set_position(place)?;
            return Ok(false);
        }
    }

    window.start_dragging()?;
    Ok(true)
}