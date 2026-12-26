//! The drag of the window on Windows.

use tauri::Window;
use winsafe::co::{SM, VK};
use winsafe::{GetAsyncKeyState, GetSystemMetrics};

/// Has Windows move the window with the pointer if the left button is down at this moment. After a start without a
/// pressed button, Tauri would start no later drag. GetAsyncKeyState knows the buttons by their place on the mouse, so
/// it is asked for the right one when the user swapped them.
pub(crate) fn Start(window: &Window) -> tauri::Result<()> {
    let isSwapped = GetSystemMetrics(SM::SWAPBUTTON) != 0_i32;
    let isDown = GetAsyncKeyState(if isSwapped { VK::RBUTTON } else { VK::LBUTTON });

    if isDown {
        window.start_dragging()?;
    }

    Ok(())
}