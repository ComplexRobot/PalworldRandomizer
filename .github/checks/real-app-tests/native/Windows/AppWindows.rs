//! The windows of the app, as Windows tells other programs of them.

use crate::Driver::Driver;
use crate::InputStep::InputStep;
use crate::LastTold::LastTold;
use crate::WindowState::WindowState;
use crate::Windows::Process::Process;
use crate::Windows::Window::{
    Ask, ChildOf, Describe, IsShown, KindOf, PlaceOf, ProcessOf, TextIn, ThreadOf, TopWindows, WindowsAbove, WindowsIn,
};
use crate::Windows::{Dialogs, DragSource, Input, Rest};
use std::error;
use std::io::{self, Error, Stdout};
use std::sync::{Arc, Mutex, PoisonError};
use windows::Win32::Foundation::{HWND, POINT, RECT};
use windows::Win32::Graphics::Gdi::ClientToScreen;
use windows::Win32::UI::Input::KeyboardAndMouse::{GetAsyncKeyState, VK_LBUTTON};
use windows::Win32::UI::WindowsAndMessaging::{
    GUI_INMOVESIZE, GUITHREADINFO, GW_OWNER, GetClientRect, GetForegroundWindow, GetGUIThreadInfo, GetWindow,
    GetWindowTextW, IsIconic, IsZoomed, SC_RESTORE, SW_MINIMIZE, SetForegroundWindow, ShowWindowAsync, WM_SYSCOMMAND,
};

/// The kind of the window in which Tao, the window library of the app, takes the messages of its threads. It counts as
/// visible, but shows nothing.
const _messageKind: &str = "Tao Thread Event Target";

/// The kind of a dialog.
const _dialogKind: &str = "#32770";

/// The start of the kind of the windows in which WebView2 draws the lists of its pages.
const _listKind: &str = "Chrome_WidgetWin_";

/// The program of WebView2.
const _webView: &str = "msedgewebview2.exe";

/// The number of a key that does nothing.
const _nothing: u32 = 135;

/// The most milliseconds of the wait until the window is back.
const _restoreWait: u32 = 5000;

/// The windows of the app that count.
#[derive(Default)]
struct Found {
    /// The window with the page.
    pub Window: Option<HWND>,
    /// The dialogs and messages.
    pub Dialogs: Vec<HWND>,
    /// The number of open lists and menus of the page.
    pub PopUpCount: usize,
}

/// Tells the driver of the windows of the app.
pub(super) struct AppWindows {
    /// The number of the process of the app.
    _process: u32,
    /// The connection to the driver.
    _driver: Arc<Driver<Stdout>>,
    /// The state that the driver knows.
    _told: Mutex<LastTold<WindowState>>,
}

impl AppWindows {
    /// Follows the windows of the process.
    pub(super) fn New(process: u32, driver: Arc<Driver<Stdout>>) -> Self {
        Self {
            _process: process,
            _driver: driver,
            _told: Mutex::new(LastTold::New("State")),
        }
    }

    /// Tells the driver the state of the windows when it differs from the one told last.
    pub(super) fn Look(&self) {
        // Two threads look, and the later state has to come last.
        let mut told = self._told.lock().unwrap_or_else(PoisonError::into_inner);
        told.Tell(&self._driver, StateOf(self.Find()));
    }

    /// Waits until the app, its web view and the window of a drag took all input before this call, and tells the state
    /// after it. Gives an error when that takes too long.
    pub(super) fn Settle(&self) -> Result<(), Box<dyn error::Error>> {
        let found = self.Find();
        let shown = found.Window.into_iter().chain(found.Dialogs);
        let own = shown.flat_map(|window| [window].into_iter().chain(WindowsIn(window)));
        let sources = TopWindows()?
            .into_iter()
            .filter(|&window| KindOf(window) == DragSource::Kind);
        Rest::WaitFor(&own.chain(sources).collect::<Vec<_>>())?;
        self.Look();
        Ok(())
    }

    /// The first open dialog or message.
    pub(super) fn OpenDialog(&self) -> Option<HWND> {
        self.Find().Dialogs.first().copied()
    }

    /// The windows of all programs that show above that of the app, the front one first, each on a line.
    pub(super) fn Above(&self) -> io::Result<String> {
        let window = self
            .Find()
            .Window
            .ok_or_else(|| Error::other("The app shows no window."))?;
        let above = WindowsAbove(window)?.into_iter();
        Ok(above.map(|other| format!("{}\n", Describe(other))).collect())
    }

    /// Brings the window to the front. Windows lets a program do that when an input that this one sent was the last of
    /// the system, so a key that does nothing goes first.
    pub(super) fn BringToFront(&self) -> io::Result<()> {
        Input::Send(&[InputStep::Key(_nothing, true), InputStep::Key(_nothing, false)])?;
        // SAFETY: The function takes a window that is gone.
        let isMoved = self
            .Find()
            .Window
            .is_none_or(|window| unsafe { SetForegroundWindow(window) }.as_bool());

        if !isMoved {
            eprintln!("Windows leaves the app behind another window.");
        }

        Ok(())
    }

    /// Minimizes the window.
    pub(super) fn Minimize(&self) -> io::Result<()> {
        let window = self
            .Find()
            .Window
            .ok_or_else(|| Error::other("The app shows no window."))?;

        // SAFETY: The function takes a window that is gone.
        if unsafe { ShowWindowAsync(window, SW_MINIMIZE) }.as_bool() {
            return Ok(());
        }

        Err(Error::last_os_error())
    }

    /// Brings the minimized window back.
    pub(super) fn Restore(&self) -> io::Result<()> {
        let window = self
            .Find()
            .Window
            .ok_or_else(|| Error::other("The app shows no window."))?;
        Ask(window, WM_SYSCOMMAND, SC_RESTORE as usize, 0, _restoreWait);

        if IsInFront(window) {
            return Ok(());
        }

        self.BringToFront()
    }

    /// The windows of the app now.
    fn Find(&self) -> Found {
        let mut found = Found::default();
        let windows = TopWindows().unwrap_or_default();
        windows
            .into_iter()
            .filter(|&window| IsShown(window))
            .for_each(|window| self.Sort(window, &mut found));
        found
    }

    /// Notes the window when it is one that counts.
    fn Sort(&self, window: HWND, found: &mut Found) {
        let process = ProcessOf(window);
        let kind = KindOf(window);

        if process != self._process {
            found.PopUpCount += usize::from(kind.starts_with(_listKind) && IsList(window, process));
        } else if kind == _dialogKind {
            found.Dialogs.push(window);
        } else if kind != _messageKind && !HasOwner(window) {
            found.Window = Some(window);
        }
    }
}

/// Whether the window belongs to another one.
fn HasOwner(window: HWND) -> bool {
    // SAFETY: The function only looks up a window.
    unsafe { GetWindow(window, GW_OWNER) }.is_ok()
}

/// Whether the window is in front.
fn IsInFront(window: HWND) -> bool {
    // SAFETY: The function only looks up a window.
    window == unsafe { GetForegroundWindow() }
}

/// Whether the window of the process is a list or a menu of a web view.
fn IsList(window: HWND, process: u32) -> bool {
    let program = Process::Open(process).and_then(|process| process.ProgramPath());
    program.is_ok_and(|program| program.ends_with(_webView))
        && PlaceOf(window).is_some_and(|place| place.right > place.left && place.bottom > place.top)
}

/// What Windows says of the found windows. An app that could not start has only a message.
fn StateOf(found: Found) -> WindowState {
    let state = found.Window.map(StateOfWindow).unwrap_or_default();
    // SAFETY: The function only looks up the state of the button, whose highest bit tells that it is down.
    let isPressed = unsafe { GetAsyncKeyState(VK_LBUTTON.0.into()) } < 0;
    let isDragged = state.IsDragged == Some(true);
    WindowState {
        IsMouseHeld: isDragged || isPressed,
        IsDragged: Some(isDragged),
        PopUpCount: found.PopUpCount,
        Dialogs: found.Dialogs.into_iter().map(Dialogs::Describe).collect(),
        ..state
    }
}

/// What Windows says of the window with the page.
fn StateOfWindow(window: HWND) -> WindowState {
    let mut inside = RECT::default();
    let mut corner = POINT::default();
    let mut title = [0; 256];
    let mut info = GUITHREADINFO {
        cbSize: size_of::<GUITHREADINFO>() as u32,
        ..GUITHREADINFO::default()
    };

    // SAFETY: The functions write into the variables alone.
    let (isKnown, length, isMaximized, isMinimized) = unsafe {
        let isKnown = GetClientRect(window, &raw mut inside).is_ok()
            && ClientToScreen(window, &raw mut corner).as_bool()
            && GetGUIThreadInfo(ThreadOf(window), &raw mut info).is_ok();
        let length = GetWindowTextW(window, &mut title);
        (isKnown, length, IsZoomed(window).as_bool(), IsIconic(window).as_bool())
    };

    // A window that ended during these questions counts as none.
    if !isKnown {
        return WindowState::default();
    }

    // The web view fills the window once the splash is gone.
    let page = ChildOf(window, "WRY_WEBVIEW").and_then(PlaceOf);
    let isPageInPlace = page.is_some_and(|page| {
        (page.left, page.top) == (corner.x, corner.y)
            && (page.right - page.left, page.bottom - page.top) == (inside.right, inside.bottom)
    });
    WindowState {
        Left: corner.x,
        Top: corner.y,
        Width: inside.right,
        Height: inside.bottom,
        Title: TextIn(&title, usize::try_from(length).unwrap_or_default()),
        IsVisible: true,
        IsActive: IsInFront(window),
        IsMaximized: isMaximized,
        IsMinimized: isMinimized,
        IsDragged: Some(info.flags.contains(GUI_INMOVESIZE)),
        IsPageInPlace: isPageInPlace,
        ..WindowState::default()
    }
}