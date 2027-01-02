//! The window of another program on Windows, from which the driver drags a file or a text.

use crate::DragOffer::DragOffer;
use crate::Driver::Driver;
use crate::SourceWord::SourceWord;
use std::error::Error;
use std::io::Stdout;
use std::mem::ManuallyDrop;
use std::sync::Arc;
use std::sync::mpsc::{Receiver, Sender, channel};
use std::thread;
use windows::Win32::Foundation::{HWND, LPARAM, LRESULT, WPARAM};
use windows::Win32::Graphics::Gdi::{COLOR_HIGHLIGHT, HBRUSH, UpdateWindow};
use windows::Win32::System::Com::{DVASPECT_CONTENT, FORMATETC, IDataObject, STGMEDIUM, STGMEDIUM_0, TYMED_HGLOBAL};
use windows::Win32::System::LibraryLoader::GetModuleHandleW;
use windows::Win32::System::Memory::{GMEM_MOVEABLE, GlobalAlloc, GlobalLock, GlobalUnlock};
use windows::Win32::System::Ole::{CF_UNICODETEXT, DROPEFFECT_COPY, DROPEFFECT_LINK, OleInitialize};
use windows::Win32::UI::Input::KeyboardAndMouse::VK_ESCAPE;
use windows::Win32::UI::Shell::{
    BHID_DataObject, IShellItem, SHCreateDataObject, SHCreateItemFromParsingName, SHDoDragDrop,
};
use windows::Win32::UI::WindowsAndMessaging::{
    CreateWindowExW, DefWindowProcW, DispatchMessageW, GetMessageW, HWND_TOPMOST, IDC_ARROW, LoadCursorW, MSG,
    PostMessageW, RegisterClassW, SWP_HIDEWINDOW, SWP_NOACTIVATE, SWP_SHOWWINDOW, SetWindowPos, WM_APP, WM_KEYDOWN,
    WM_LBUTTONDOWN, WNDCLASSW, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_TOPMOST, WS_POPUP,
};
use windows::core::{Error as WindowsError, HSTRING, PCWSTR, Result, w};

/// The message that tells the window of a new offer.
const _offerMessage: u32 = WM_APP + 1;

/// The kind of the window.
pub const Kind: &str = "Drag source";

/// The window, which lives on a thread of its own, because a drag holds its thread. It tells the driver the words of
/// `SourceWord`.
pub(super) struct DragSource {
    /// The number by which Windows knows the window.
    _window: isize,
    /// Takes the offers to the window.
    _offers: Sender<DragOffer>,
}

impl DragSource {
    /// Makes the window, which stays hidden.
    pub(super) fn Start(driver: Arc<Driver<Stdout>>) -> std::result::Result<Self, Box<dyn Error>> {
        let (offers, taking) = channel();
        let (sender, made) = channel();
        thread::spawn(move || {
            let window = MakeWindow();
            let isMade = sender.send(window.clone().map(|window| window.0 as isize)).is_ok();

            if let Some(window) = window.ok().filter(|_| isMade) {
                Follow(window, &taking, &driver);
            }
        });
        Ok(Self {
            _window: made.recv()??,
            _offers: offers,
        })
    }

    /// Shows the window with the offer, or hides it when the offer has no size. A drag that still goes on ends first,
    /// without an effect, because its loop takes the key Escape. The window itself does nothing with that.
    pub(super) fn Show(&self, offer: DragOffer) -> std::result::Result<(), Box<dyn Error>> {
        let window = Some(HWND(self._window as *mut _));
        self._offers.send(offer)?;

        // SAFETY: The messages carry nothing but the number of a key.
        unsafe {
            PostMessageW(window, WM_KEYDOWN, WPARAM(VK_ESCAPE.0.into()), LPARAM(0))?;
            PostMessageW(window, _offerMessage, WPARAM(0), LPARAM(0))?;
        }

        Ok(())
    }
}

/// Makes the window on this thread. It never takes the keys from the app.
fn MakeWindow() -> Result<HWND> {
    /// Leaves each message to Windows.
    unsafe extern "system" fn Take(window: HWND, message: u32, word: WPARAM, data: LPARAM) -> LRESULT {
        // SAFETY: Windows hands over what this function takes.
        unsafe { DefWindowProcW(window, message, word, data) }
    }

    let kind = HSTRING::from(Kind);

    // SAFETY: The names live during the calls, and the thread of the window is this one.
    unsafe {
        OleInitialize(None)?;
        let program = GetModuleHandleW(None)?.into();
        let class = WNDCLASSW {
            lpfnWndProc: Some(Take),
            hInstance: program,
            lpszClassName: PCWSTR(kind.as_ptr()),
            hbrBackground: HBRUSH((COLOR_HIGHLIGHT.0 + 1) as usize as *mut _),
            hCursor: LoadCursorW(None, IDC_ARROW)?,
            ..WNDCLASSW::default()
        };

        if RegisterClassW(&raw const class) == 0 {
            return Err(WindowsError::from_thread());
        }

        let style = WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST;
        CreateWindowExW(
            style,
            &kind,
            w!(""),
            WS_POPUP,
            0,
            0,
            1,
            1,
            None,
            None,
            Some(program),
            None,
        )
    }
}

/// Takes the messages of the window until the program ends.
fn Follow(window: HWND, offers: &Receiver<DragOffer>, driver: &Driver<Stdout>) {
    let mut message = MSG::default();
    let mut offer = DragOffer::default();

    // SAFETY: The function writes into the variable alone.
    while unsafe { GetMessageW(&raw mut message, None, 0, 0) }.0 > 0_i32 {
        if message.message == WM_LBUTTONDOWN {
            let dragged = Drag(window, &offer).map(|()| SourceWord::Ended);

            // An order during the drag ended it. The loop of the drag took the message of that order.
            if !TakeOrder(window, offers, &mut offer, driver) {
                Tell(driver, dragged);
            }
        } else if message.message == _offerMessage {
            TakeOrder(window, offers, &mut offer, driver);
        } else {
            // SAFETY: The message is the one that Windows gave.
            unsafe {
                DispatchMessageW(&raw const message);
            }
        }
    }
}

/// Does the last order that waits, whose offer then is that of the window. Gives whether an order waited.
fn TakeOrder(window: HWND, offers: &Receiver<DragOffer>, offer: &mut DragOffer, driver: &Driver<Stdout>) -> bool {
    let Some(next) = offers.try_iter().last() else {
        return false;
    };
    *offer = next;
    Tell(driver, Place(window, offer));
    true
}

/// Tells the driver the word.
fn Tell(driver: &Driver<Stdout>, word: Result<SourceWord>) {
    match word {
        Ok(word) => driver.Tell("Source", &word.Text()),
        Err(failure) => SourceWord::Report(&failure),
    }
}

/// Shows the window at the place of the offer, or hides it when the offer has no size.
fn Place(window: HWND, offer: &DragOffer) -> Result<SourceWord> {
    let size = offer.Size;
    let (change, word) = if size > 0_i32 {
        (SWP_SHOWWINDOW, SourceWord::Ready)
    } else {
        (SWP_HIDEWINDOW, SourceWord::Hidden)
    };

    // SAFETY: The window belongs to this thread.
    unsafe {
        SetWindowPos(
            window,
            Some(HWND_TOPMOST),
            offer.Left,
            offer.Top,
            size,
            size,
            SWP_NOACTIVATE | change,
        )?;
        UpdateWindow(window).ok()?;
    }

    Ok(word)
}

/// Drags what the window offers until the user lets go of it.
fn Drag(window: HWND, offer: &DragOffer) -> Result<()> {
    let data = if offer.IsText {
        TextData(&offer.Value)
    } else {
        FileData(&offer.Value)
    }?;

    // SAFETY: The window belongs to this thread, which has OLE.
    unsafe {
        SHDoDragDrop(Some(window), &data, None, DROPEFFECT_COPY | DROPEFFECT_LINK)?;
    }

    Ok(())
}

/// The data of the file, as Explorer gives it.
fn FileData(path: &str) -> Result<IDataObject> {
    // SAFETY: The path lives during the call.
    unsafe {
        let file: IShellItem = SHCreateItemFromParsingName(&HSTRING::from(path), None)?;
        file.BindToHandler(None, &BHID_DataObject)
    }
}

/// The data of the text.
fn TextData(text: &str) -> Result<IDataObject> {
    let letters: Vec<u16> = text.encode_utf16().chain([0]).collect();
    let format = FORMATETC {
        cfFormat: CF_UNICODETEXT.0,
        dwAspect: DVASPECT_CONTENT.0,
        lindex: -1,
        tymed: TYMED_HGLOBAL.0 as u32,
        ..FORMATETC::default()
    };

    // SAFETY: The memory has room for the letters, and belongs to the data from the last call on.
    unsafe {
        let memory = GlobalAlloc(GMEM_MOVEABLE, size_of_val(letters.as_slice()))?;
        let start = GlobalLock(memory).cast::<u16>();

        if start.is_null() {
            return Err(WindowsError::from_thread());
        }

        start.copy_from_nonoverlapping(letters.as_ptr(), letters.len());

        // The function gives zero for the last lock too, and then no error.
        GlobalUnlock(memory).or_else(|failure| failure.code().ok())?;

        let medium = STGMEDIUM {
            tymed: TYMED_HGLOBAL.0 as u32,
            u: STGMEDIUM_0 { hGlobal: memory },
            pUnkForRelease: ManuallyDrop::new(None),
        };
        let data: IDataObject = SHCreateDataObject(None, None, None)?;
        data.SetData(&raw const format, &raw const medium, true)?;
        Ok(data)
    }
}