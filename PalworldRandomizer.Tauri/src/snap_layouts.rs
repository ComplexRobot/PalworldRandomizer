//! Snap layouts of Windows 11 for the maximize button that the page draws. Windows opens them over the window that
//! answers its hit test with the maximize button, and the web view answers all of its own, so a child window without a
//! picture lies over the button.
use std::error::Error;
use tauri::Window;
use windows::{
    Win32::{Foundation::*, System::LibraryLoader::GetModuleHandleW, UI::WindowsAndMessaging::*},
    core::{PCWSTR, w},
};

const CLASS: PCWSTR = w!("PalworldRandomizerMaximizeButton");

/// The width and the height of each window button of the page, the second of which from the right maximizes, in CSS
/// pixels.
const BUTTON: f64 = 46.0;

/// Opens the child window over the maximize button.
pub fn open(window: &Window) -> Result<(), Box<dyn Error>> {
    unsafe {
        let instance = Some(GetModuleHandleW(None)?.into());
        let class = WNDCLASSW { lpfnWndProc: Some(answer), lpszClassName: CLASS, ..Default::default() };
        RegisterClassW(&class);
        let style = WS_CHILD | WS_VISIBLE | WS_CLIPSIBLINGS;
        let parent = Some(window.hwnd()?);
        CreateWindowExW(Default::default(), CLASS, None, style, 0, 0, 0, 0, parent, None, instance, None)?;
    }
    follow(window)
}

/// Moves the child window, once it is open, to the place of the button in the size that the window has now.
pub fn follow(window: &Window) -> Result<(), Box<dyn Error>> {
    let size = (BUTTON * window.scale_factor()?).round() as i32;
    let left = window.inner_size()?.width as i32 - 2 * size;
    unsafe {
        if let Ok(button) = FindWindowExW(Some(window.hwnd()?), None, CLASS, None) {
            SetWindowPos(button, Some(HWND_TOP), left, 0, size, size, SWP_NOACTIVATE)?;
        }
    }
    Ok(())
}

/// Answers the messages of the child window: it is the maximize button, and a click on it maximizes or restores.
unsafe extern "system" fn answer(button: HWND, message: u32, first: WPARAM, second: LPARAM) -> LRESULT {
    unsafe {
        match message {
            WM_NCHITTEST => return LRESULT(HTMAXBUTTON as isize),
            WM_NCLBUTTONDOWN => {}
            WM_NCLBUTTONUP => {
                if let Ok(window) = GetParent(button) {
                    let command = if IsZoomed(window).as_bool() { SC_RESTORE } else { SC_MAXIMIZE };
                    _ = PostMessageW(Some(window), WM_SYSCOMMAND, WPARAM(command as usize), LPARAM(0));
                }
            }
            _ => return DefWindowProcW(button, message, first, second),
        }
    }
    LRESULT(0)
}
