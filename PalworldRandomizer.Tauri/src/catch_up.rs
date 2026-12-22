//! The start of a drag on Windows, which goes from where the pointer is when the page's message arrives.
use tauri::Window;
use tauri_runtime::ResizeDirection as Edge;
use windows::Win32::{Foundation::*, UI::WindowsAndMessaging::*};

/// Moves the window, or its dragged edges, the way that the pointer went since the press at the point, which the page
/// gives in its own pixels.
pub fn catch_up(window: &Window, press: [f64; 2], edge: Option<Edge>) -> tauri::Result<()> {
    if window.is_maximized()? {
        return Ok(());
    }
    use Edge::*;
    let scale = window.scale_factor()?;
    let [left, top] = press.map(|place| (place * scale).round() as i32);
    let (mut pointer, mut bounds) = (POINT::default(), RECT::default());
    let handle = window.hwnd()?;
    unsafe {
        GetCursorPos(&mut pointer).expect("Windows tells no place of the pointer.");
        GetWindowRect(handle, &mut bounds).expect("Windows tells no place of the window.");
        let (across, down) = (pointer.x - left, pointer.y - top);
        if matches!(edge, None | Some(West | NorthWest | SouthWest)) {
            bounds.left += across;
        }
        if matches!(edge, None | Some(East | NorthEast | SouthEast)) {
            bounds.right += across;
        }
        if matches!(edge, None | Some(North | NorthWest | NorthEast)) {
            bounds.top += down;
        }
        if matches!(edge, None | Some(South | SouthWest | SouthEast)) {
            bounds.bottom += down;
        }
        let (width, height) = (bounds.right - bounds.left, bounds.bottom - bounds.top);
        SetWindowPos(handle, None, bounds.left, bounds.top, width, height, SWP_NOZORDER | SWP_NOACTIVATE)
            .expect("Windows does not move the window.");
    }
    Ok(())
}
