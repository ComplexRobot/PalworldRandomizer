//! Questions to any window, which can belong to a program that hangs.

use crate::Windows::Process::Process;
use crate::Windows::Text::TextIn;
use std::ptr::from_mut;
use windows::Win32::Foundation::{ERROR_TIMEOUT, HWND, LPARAM, POINT, RECT, WPARAM};
use windows::Win32::Graphics::Dwm::{DWMWA_CLOAKED, DwmGetWindowAttribute};
use windows::Win32::UI::WindowsAndMessaging::{
    EnumChildWindows, EnumWindows, FindWindowExW, GUITHREADINFO, GetClassNameW, GetForegroundWindow, GetGUIThreadInfo,
    GetWindowRect, GetWindowThreadProcessId, IsWindowVisible, SMTO_ABORTIFHUNG, SendMessageTimeoutW, WM_GETTEXT,
    WNDENUMPROC, WindowFromPoint,
};
use windows::core::{BOOL, Error, HSTRING, PCWSTR, Result};

/// The most letters of a text that count.
const _textLimit: usize = 4096;

/// The most milliseconds of the wait for a text.
const _textWait: u32 = 200;

/// The bits of half of a value that a message carries.
const _half: u32 = 0xFFFF;

/// The number of those bits.
const _halfBits: u32 = 16;

/// The windows of all programs, from front to back.
pub(super) fn TopWindows() -> Result<Vec<HWND>> {
    List(|note, list| {
        // SAFETY: The function takes what List gives.
        unsafe { EnumWindows(note, list) }
    })
}

/// The windows inside the window, at any depth.
pub(super) fn WindowsIn(window: HWND) -> Vec<HWND> {
    let found = List(|note, list| {
        // SAFETY: The function takes what List gives. The truth that it gives has no meaning.
        let isDone = unsafe { EnumChildWindows(Some(window), note, list) };
        isDone.ok().or(Ok(()))
    });
    found.unwrap_or_default()
}

/// The windows that the function names to the callback, which gets the list as its second value.
fn List(enumerate: impl FnOnce(WNDENUMPROC, LPARAM) -> Result<()>) -> Result<Vec<HWND>> {
    /// Notes a window in the list.
    unsafe extern "system" fn Note(window: HWND, list: LPARAM) -> BOOL {
        // SAFETY: The number is the address of the list below, which nothing else uses during the call.
        unsafe { &mut *(list.0 as *mut Vec<HWND>) }.push(window);
        true.into()
    }

    let mut windows = Vec::new();
    enumerate(Some(Note), LPARAM(from_mut(&mut windows) as isize))?;
    Ok(windows)
}

/// The first window of the kind right inside the window.
pub(super) fn ChildOf(window: HWND, kind: &str) -> Option<HWND> {
    // SAFETY: The function only looks up a window, and the name of the kind lives during the call.
    unsafe { FindWindowExW(Some(window), None, &HSTRING::from(kind), PCWSTR::null()) }.ok()
}

/// The most letters that Windows takes for the name of a kind.
const _kindLimit: usize = 256;

/// The kind of the window, by the name that its program gave it.
pub(super) fn KindOf(window: HWND) -> String {
    let mut kind = [0; _kindLimit];
    // SAFETY: The function writes into the variable alone, and gives 0 for a window that is gone.
    let length = unsafe { GetClassNameW(window, &mut kind) };
    TextIn(&kind, usize::try_from(length).unwrap_or_default())
}

/// The process of the window.
pub(super) fn ProcessOf(window: HWND) -> u32 {
    let mut process = 0;

    // SAFETY: The function writes into the variable alone, and leaves it for a window that is gone.
    unsafe {
        GetWindowThreadProcessId(window, Some(&raw mut process));
    }

    process
}

/// The thread that takes the messages of the window.
pub(super) fn ThreadOf(window: HWND) -> u32 {
    // SAFETY: The function only looks up a window.
    unsafe { GetWindowThreadProcessId(window, None) }
}

/// The kind of the window, the name of its program and its left, top, right and bottom on the screen, with a tab
/// between them. The driver splits this at the tabs and looks for kinds in it, and shows it in the text of a failure.
pub(super) fn Describe(window: HWND) -> String {
    let RECT {
        left,
        top,
        right,
        bottom,
    } = PlaceOf(window).unwrap_or_default();
    let program = Process::ProgramOf(ProcessOf(window)).map_or_else(
        |failure| failure.message(),
        |path| path.rsplit('\\').next().unwrap_or_default().to_owned(),
    );
    format!("{}\t{program}\t{left},{top},{right},{bottom}", KindOf(window))
}

/// The windows of all programs that show above the window, from front to back.
pub(super) fn WindowsAbove(window: HWND) -> Result<Vec<HWND>> {
    let above = TopWindows()?.into_iter().take_while(|&other| other != window);
    Ok(above.filter(|&other| IsShown(other) && !IsCloaked(other)).collect())
}

/// What Windows says of the input to the thread of the window, or none for a window that is gone.
pub(super) fn InputStateOf(window: HWND) -> Option<GUITHREADINFO> {
    let mut state = GUITHREADINFO {
        cbSize: size_of::<GUITHREADINFO>() as u32,
        ..GUITHREADINFO::default()
    };
    // SAFETY: The function writes into the variable alone.
    unsafe { GetGUIThreadInfo(ThreadOf(window), &raw mut state) }.ok()?;
    Some(state)
}

/// Whether the window is in front.
pub(super) fn IsInFront(window: HWND) -> bool {
    // SAFETY: The function only looks up a window.
    window == unsafe { GetForegroundWindow() }
}

/// Whether the window shows.
pub(super) fn IsShown(window: HWND) -> bool {
    // SAFETY: The function only looks up a window.
    unsafe { IsWindowVisible(window) }.as_bool()
}

/// Whether Windows hides a window that counts as one that shows, such as one of an app that sleeps.
fn IsCloaked(window: HWND) -> bool {
    let mut reason = 0_u32;
    let size = size_of_val(&reason) as u32;
    // SAFETY: The function writes a number of this size into the variable.
    let answer = unsafe { DwmGetWindowAttribute(window, DWMWA_CLOAKED, (&raw mut reason).cast(), size) };
    answer.is_ok() && reason != 0
}

/// The place of the window on the screen, or none for a window that is gone.
pub(super) fn PlaceOf(window: HWND) -> Option<RECT> {
    let mut place = RECT::default();
    // SAFETY: The function writes into the variable alone.
    unsafe { GetWindowRect(window, &raw mut place) }.ok()?;
    Some(place)
}

/// The window at the point of the screen.
pub(super) fn WindowAt((left, top): (i32, i32)) -> HWND {
    // SAFETY: The function only looks up a window.
    unsafe { WindowFromPoint(POINT { x: left, y: top }) }
}

/// Sends the message to the window and gives its answer, or none when it does not answer in so many milliseconds.
pub(super) fn Ask(window: HWND, message: u32, word: usize, data: isize, limit: u32) -> Option<usize> {
    let mut answer = 0;
    let (word, data) = (WPARAM(word), LPARAM(data));
    // SAFETY: The callers hand over what the message takes.
    let result = unsafe {
        SendMessageTimeoutW(
            window,
            message,
            word,
            data,
            SMTO_ABORTIFHUNG,
            limit,
            Some(&raw mut answer),
        )
    };
    (result.0 != 0).then_some(answer)
}

/// The value of a message with the lower bits of the two numbers as its lower and its upper half.
pub(super) fn Halves(lower: u32, upper: u32) -> u32 {
    (upper & _half) << _halfBits | (lower & _half)
}

/// The text of the window. Gives an error when the window is gone or does not answer in time.
pub(super) fn TextOf(window: HWND) -> Result<String> {
    let mut text = vec![0_u16; _textLimit];
    let length = Ask(window, WM_GETTEXT, _textLimit, text.as_mut_ptr() as isize, _textWait);
    let length = length.ok_or_else(|| Error::new(ERROR_TIMEOUT.to_hresult(), "A window does not tell its text."))?;
    Ok(TextIn(&text, length))
}