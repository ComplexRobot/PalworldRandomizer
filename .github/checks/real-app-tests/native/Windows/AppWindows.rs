//! The windows of the app, as Windows tells other programs of them.

use crate::Clock::Repeat;
use crate::Dialog::{Dialog, NoButton, NoFileDialog};
use crate::Driver::Driver;
use crate::InputStep::InputStep;
use crate::LastTold::LastTold;
use crate::WindowState::WindowState;
use crate::Windows::Process::{Process, WebView};
use crate::Windows::Text::TextIn;
use crate::Windows::Window::{
    Ask, ChildOf, Describe, InputStateOf, IsInFront, IsShown, KindOf, PlaceOf, ProcessOf, TopWindows, WindowsAbove,
    WindowsIn,
};
use crate::Windows::{Dialogs, DragSource, Input, Rest};
use std::error;
use std::io::{self, Error, Stdout};
use std::sync::{Arc, Mutex, PoisonError};
use std::time::Duration;
use windows::Win32::Foundation::{HWND, POINT, RECT};
use windows::Win32::Graphics::Gdi::ClientToScreen;
use windows::Win32::UI::Input::KeyboardAndMouse::{GetAsyncKeyState, VK_F24, VK_LBUTTON};
use windows::Win32::UI::WindowsAndMessaging::{
    GUI_INMOVESIZE, GW_OWNER, GetClientRect, GetWindow, GetWindowTextW, IsHungAppWindow, IsIconic, IsZoomed,
    SC_RESTORE, SW_MINIMIZE, SetForegroundWindow, ShowWindowAsync, WM_NULL, WM_SYSCOMMAND,
};

/// The kind of the window in which Tao, the window library of the app, takes the messages of its threads. It counts as
/// visible, but shows nothing.
const _messageKind: &str = "Tao Thread Event Target";

/// The kind of a dialog.
const _dialogKind: &str = "#32770";

/// The kind of the window that holds the page.
const _pageKind: &str = "WRY_WEBVIEW";

/// The start of the kind of the windows in which WebView2 draws the lists of its pages.
const _listKindStart: &str = "Chrome_WidgetWin_";

/// The number of the key F24, which does nothing.
const _idleKey: u32 = VK_F24.0 as u32;

/// The longest wait for the state or the text of dialogs that open and close meanwhile.
const _dialogLimit: Duration = Duration::from_secs(1);

/// The most letters of the title that count.
const _titleLimit: usize = 256;

/// The longest wait until Windows lets the window come to the front.
const _frontLimit: Duration = Duration::from_secs(1);

/// The most milliseconds of the wait for an answer of the window, which a healthy app gives in less than one.
const _answerWait: u32 = 100;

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

    /// Tells the driver the state of the windows when it differs from the one told last. A dialog that opens or closes
    /// at this moment gives an error for a part that is gone, so this looks again. When a dialog still does not answer,
    /// the state says so and tells the rest.
    pub(super) fn Look(&self) -> windows::core::Result<()> {
        // Two threads look, and the later state has to come last.
        let mut told = self._told.lock().unwrap_or_else(PoisonError::into_inner);
        let state = match Repeat(_dialogLimit, || StateOf(self.Find()?, Dialogs::Describe)) {
            Ok(state) => state,
            // When the windows could not be found, that fails here again.
            Err(_) => StateOf(self.Find()?, |dialog| Ok(Dialogs::DescribeAny(dialog)))?,
        };
        told.Tell(&self._driver, state);
        Ok(())
    }

    /// Waits until the app, its web view and the window of a drag took all input before this call, and tells the state
    /// after it. Gives an error when that takes too long.
    pub(super) fn Settle(&self) -> Result<(), Box<dyn error::Error>> {
        let found = self.Find()?;
        let shown = found.Window.into_iter().chain(found.Dialogs);
        let own = shown.flat_map(|window| [window].into_iter().chain(WindowsIn(window)));
        let sources = TopWindows()?
            .into_iter()
            .filter(|&window| KindOf(window) == DragSource::Kind);
        Rest::WaitFor(&own.chain(sources).collect::<Vec<_>>())?;
        self.Look()?;
        Ok(())
    }

    /// Puts the path into the open dialog for a file, and tells the state after it.
    pub(super) fn SelectFile(&self, path: &str) -> Result<(), Box<dyn error::Error>> {
        let done = Dialogs::SelectFile(self.OpenDialog()?.ok_or(NoFileDialog)?, path);
        self.Look()?;
        done
    }

    /// Has the open dialog show the files of the type with the name.
    pub(super) fn ChooseType(&self, name: &str) -> Result<(), Box<dyn error::Error>> {
        Dialogs::ChooseType(self.OpenDialog()?.ok_or(NoFileDialog)?, name)
    }

    /// Clicks the button with the label in the open message.
    pub(super) fn ClickButton(&self, label: &str) -> Result<(), Box<dyn error::Error>> {
        Dialogs::ClickButton(self.OpenDialog()?.ok_or(NoButton)?, label)
    }

    /// What the open message says, or nothing while none is open. One that opens or closes at this moment gives an
    /// error for a part that is gone, so this asks again. Tells the state after it, so that the driver knows the
    /// buttons of a message whose text it knows.
    pub(super) fn MessageText(&self) -> windows::core::Result<String> {
        let text = Repeat(_dialogLimit, || {
            self.OpenDialog()?.map(Dialogs::MessageText).transpose()
        })?;
        self.Look()?;
        Ok(text.unwrap_or_default())
    }

    /// The windows of all programs that show above that of the app, the front one first, each on a line.
    pub(super) fn Above(&self) -> io::Result<String> {
        let window = self.Window()?;
        let above = WindowsAbove(window)?.into_iter();
        Ok(above.map(|other| format!("{}\n", Describe(other))).collect())
    }

    /// Brings the window to the front. Windows lets a program do that when an input that this one sent was the last of
    /// the system, so a key that does nothing goes first.
    pub(super) fn BringToFront(&self) -> io::Result<()> {
        Repeat(_frontLimit, || {
            let window = self.Window()?;
            Input::Send(&[InputStep::Key(_idleKey, true), InputStep::Key(_idleKey, false)])?;

            // SAFETY: The function takes a window that is gone.
            if unsafe { SetForegroundWindow(window) }.as_bool() {
                return Ok(());
            }

            Err(Error::other("Windows leaves the app behind another window."))
        })
    }

    /// Minimizes the window.
    pub(super) fn Minimize(&self) -> io::Result<()> {
        let window = self.Window()?;

        // SAFETY: The function takes a window that is gone.
        if unsafe { ShowWindowAsync(window, SW_MINIMIZE) }.as_bool() {
            return Ok(());
        }

        Err(Error::last_os_error())
    }

    /// Brings the minimized window back.
    pub(super) fn Restore(&self) -> io::Result<()> {
        let window = self.Window()?;
        Ask(window, WM_SYSCOMMAND, SC_RESTORE as usize, 0, _restoreWait)
            .ok_or_else(|| Error::other(format!("The window did not come back within {_restoreWait} ms.")))?;

        if IsInFront(window) {
            return Ok(());
        }

        self.BringToFront()
    }

    /// The first open dialog or message.
    fn OpenDialog(&self) -> windows::core::Result<Option<HWND>> {
        Ok(self.Find()?.Dialogs.first().copied())
    }

    /// Whether the window with the page answers a message. An app without one counts as answering.
    pub(super) fn IsAnswering(&self) -> windows::core::Result<bool> {
        let window = self.Find()?.Window;
        Ok(window.is_none_or(|window| Ask(window, WM_NULL, 0, 0, _answerWait).is_some()))
    }

    /// The window with the page.
    fn Window(&self) -> io::Result<HWND> {
        let window = self.Find()?.Window;
        window.ok_or_else(|| Error::other("The app shows no window."))
    }

    /// The windows of the app now.
    fn Find(&self) -> windows::core::Result<Found> {
        let mut found = Found::default();
        TopWindows()?
            .into_iter()
            .filter(|&window| IsShown(window))
            .for_each(|window| self.Sort(window, &mut found));
        Ok(found)
    }

    /// Notes the window when it is one that counts.
    fn Sort(&self, window: HWND, found: &mut Found) {
        let process = ProcessOf(window);
        let kind = KindOf(window);

        if process != self._process {
            found.PopUpCount += usize::from(kind.starts_with(_listKindStart) && IsList(window, process));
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

/// Whether the window of the process is a list or a menu of a web view.
fn IsList(window: HWND, process: u32) -> bool {
    Process::ProgramOf(process).is_ok_and(|program| program.ends_with(WebView))
        && PlaceOf(window).is_some_and(|place| place.right > place.left && place.bottom > place.top)
}

/// What Windows says of the found windows, with what the function tells of each dialog. An app that could not start has
/// only a message. Gives an error when the function does.
fn StateOf(
    found: Found,
    describe: impl Fn(HWND) -> windows::core::Result<Dialog>,
) -> windows::core::Result<WindowState> {
    let state = found.Window.map(StateOfWindow).unwrap_or_default();
    // SAFETY: The function only looks up the state of the button, whose highest bit tells that it is down.
    let isPressed = unsafe { GetAsyncKeyState(VK_LBUTTON.0.into()) } < 0;
    let isDragged = state.IsDragged == Some(true);
    let dialogs = found.Dialogs.into_iter().map(describe);
    Ok(WindowState {
        IsMouseHeld: isDragged || isPressed,
        IsDragged: Some(isDragged),
        PopUpCount: found.PopUpCount,
        Dialogs: dialogs.collect::<windows::core::Result<_>>()?,
        ..state
    })
}

/// What Windows says of the window with the page.
fn StateOfWindow(window: HWND) -> WindowState {
    let mut inside = RECT::default();
    let mut corner = POINT::default();
    let mut title = [0; _titleLimit];

    // SAFETY: The functions write into the variables alone.
    let (isKnown, length, isMaximized, isMinimized, isHung) = unsafe {
        let isKnown =
            GetClientRect(window, &raw mut inside).is_ok() && ClientToScreen(window, &raw mut corner).as_bool();
        let length = GetWindowTextW(window, &mut title);
        let isHung = IsHungAppWindow(window).as_bool();
        (
            isKnown,
            length,
            IsZoomed(window).as_bool(),
            IsIconic(window).as_bool(),
            isHung,
        )
    };

    // A window that ended during these questions counts as none.
    let Some(input) = InputStateOf(window).filter(|_| isKnown) else {
        return WindowState::default();
    };

    // The web view fills the window once the splash is gone.
    let page = ChildOf(window, _pageKind).and_then(PlaceOf);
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
        IsDragged: Some(input.flags.contains(GUI_INMOVESIZE)),
        IsHung: Some(isHung),
        IsPageInPlace: isPageInPlace,
        ..WindowState::default()
    }
}