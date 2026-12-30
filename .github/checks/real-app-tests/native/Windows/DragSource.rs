//! The window of another program on Windows, from which the driver drags a file or a text.

use crate::DragOffer::DragOffer;
use crate::Driver::Driver;
use std::error::Error;
use std::io::Stdout;
use std::mem::ManuallyDrop;
use std::ptr::null_mut;
use std::sync::Arc;
use std::sync::mpsc::{Receiver, Sender, channel};
use std::thread;
use windows::Win32::Foundation::{HWND, LPARAM, LRESULT, WPARAM};
use windows::Win32::Graphics::Gdi::{COLOR_HIGHLIGHT, HBRUSH, UpdateWindow};
use windows::Win32::System::Com::{DVASPECT_CONTENT, FORMATETC, IDataObject, STGMEDIUM, STGMEDIUM_0, TYMED_HGLOBAL};
use windows::Win32::System::LibraryLoader::GetModuleHandleW;
use windows::Win32::System::Memory::{GMEM_MOVEABLE, GlobalAlloc, GlobalLock, GlobalUnlock};
use windows::Win32::System::Ole::{CF_UNICODETEXT, DROPEFFECT_COPY, DROPEFFECT_LINK, OleInitialize};
use windows::Win32::UI::Shell::{
    BHID_DataObject, IShellItem, SHCreateDataObject, SHCreateItemFromParsingName, SHDoDragDrop,
};
use windows::Win32::UI::WindowsAndMessaging::{
    CreateWindowExW, DefWindowProcW, DispatchMessageW, GetMessageW, HWND_TOPMOST, IDC_ARROW, LoadCursorW, MSG,
    PostMessageW, RegisterClassW, SWP_HIDEWINDOW, SWP_NOACTIVATE, SWP_SHOWWINDOW, SetWindowPos, WM_APP, WM_LBUTTONDOWN,
    WNDCLASSW, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW, WS_EX_TOPMOST, WS_POPUP,
};
use windows::core::{Error as WindowsError, HSTRING, Result, w};

/// The message that tells the window of a new offer.
const _offerMessage: u32 = WM_APP + 1;

/// The window, which lives on a thread of its own, because a drag holds its thread. It tells the driver of itself: "ready"
/// when it shows, "hidden" when it does not, and "ended" after a drag.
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

    /// Shows the window with the offer, or hides it when the offer has no size.
    pub(super) fn Show(&self, offer: DragOffer) -> std::result::Result<(), Box<dyn Error>> {
        self._offers.send(offer)?;
        // SAFETY: The message carries nothing.
        unsafe { PostMessageW(Some(HWND(self._window as *mut _)), _offerMessage, WPARAM(0), LPARAM(0)) }?;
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

    // SAFETY: The names live as long as the program, and the thread of the window is this one.
    unsafe {
        OleInitialize(None)?;
        let program = GetModuleHandleW(None)?.into();
        let kind = WNDCLASSW {
            lpfnWndProc: Some(Take),
            hInstance: program,
            lpszClassName: w!("Drag source"),
            hbrBackground: HBRUSH((COLOR_HIGHLIGHT.0 + 1) as usize as *mut _),
            hCursor: LoadCursorW(None, IDC_ARROW)?,
            ..WNDCLASSW::default()
        };

        if RegisterClassW(&raw const kind) == 0 {
            return Err(WindowsError::from_thread());
        }

        let style = WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST;
        let name = kind.lpszClassName;
        CreateWindowExW(
            style,
            name,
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
        let done = match message.message {
            _offerMessage => {
                offer = offers.try_iter().last().unwrap_or(offer);
                Place(window, &offer).map(|()| if offer.Size > 0_i32 { "ready" } else { "hidden" })
            }
            WM_LBUTTONDOWN => Drag(window, &offer).map(|()| "ended"),
            _ => {
                // SAFETY: The message is the one that Windows gave.
                unsafe {
                    DispatchMessageW(&raw const message);
                }

                continue;
            }
        };

        match done {
            Ok(word) => driver.Tell("Source", &word),
            Err(failure) => eprintln!("The window of the drags does not work: {failure}"),
        }
    }
}

/// Shows the window at the place of the offer, or hides it.
fn Place(window: HWND, offer: &DragOffer) -> Result<()> {
    let size = offer.Size;
    let change = if size > 0_i32 { SWP_SHOWWINDOW } else { SWP_HIDEWINDOW };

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
        UpdateWindow(window).ok()
    }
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
        ptd: null_mut(),
        dwAspect: DVASPECT_CONTENT.0,
        lindex: -1,
        tymed: TYMED_HGLOBAL.0 as u32,
    };

    // SAFETY: The memory has room for the letters, and belongs to the data from the last call on.
    unsafe {
        let memory = GlobalAlloc(GMEM_MOVEABLE, size_of_val(letters.as_slice()))?;
        let start = GlobalLock(memory).cast::<u16>();

        if start.is_null() {
            return Err(WindowsError::from_thread());
        }

        start.copy_from_nonoverlapping(letters.as_ptr(), letters.len());
        GlobalUnlock(memory)?;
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