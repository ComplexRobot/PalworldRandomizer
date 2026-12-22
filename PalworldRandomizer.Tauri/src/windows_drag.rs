//! Drags of the window on Windows from the point of the press. Tauri's own calls start them where the pointer is when the
//! page's message arrives.
use tauri::Window;
use tauri_runtime::ResizeDirection as Edge;
use windows::Win32::{Foundation::*, UI::Input::KeyboardAndMouse::ReleaseCapture, UI::WindowsAndMessaging::*};

/// Has Windows move the window, or resize it at the edge, from the point, which the page gives in its own pixels.
pub fn start(window: &Window, point: (f64, f64), edge: Option<Edge>) -> tauri::Result<()> {
    let scale = window.scale_factor()?;
    let [left, top] = [point.0, point.1].map(|place| (place * scale).round() as i32 & 0xFFFF);
    let part = match edge {
        None => HTCAPTION,
        Some(Edge::North) => HTTOP,
        Some(Edge::South) => HTBOTTOM,
        Some(Edge::West) => HTLEFT,
        Some(Edge::East) => HTRIGHT,
        Some(Edge::NorthWest) => HTTOPLEFT,
        Some(Edge::NorthEast) => HTTOPRIGHT,
        Some(Edge::SouthWest) => HTBOTTOMLEFT,
        Some(Edge::SouthEast) => HTBOTTOMRIGHT,
    };
    let place = LPARAM((top << 16 | left) as isize);
    unsafe {
        _ = ReleaseCapture();
        _ = PostMessageW(Some(window.hwnd()?), WM_NCLBUTTONDOWN, WPARAM(part as usize), place);
    }
    Ok(())
}
