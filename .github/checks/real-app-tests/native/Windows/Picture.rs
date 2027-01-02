//! A picture of the whole screen.

use std::error::Error;
use std::io;
use std::ptr::null_mut;
use windows::Win32::Graphics::Gdi::{
    BitBlt, CreateCompatibleBitmap, CreateCompatibleDC, GetDC, HPALETTE, SRCCOPY, SelectObject,
};
use windows::Win32::Graphics::GdiPlus::{
    GdipCreateBitmapFromHBITMAP, GdipSaveImageToFile, GdiplusStartup, GdiplusStartupInput, Ok as Done, Status,
};
use windows::Win32::UI::WindowsAndMessaging::{
    GetSystemMetrics, SM_CXVIRTUALSCREEN, SM_CYVIRTUALSCREEN, SM_XVIRTUALSCREEN, SM_YVIRTUALSCREEN,
};
use windows::core::{GUID, HSTRING};

/// The part of GDI+ that writes PNG files.
const _png: GUID = GUID::from_u128(0x557C_F406_1A04_11D3_9A73_0000_F81E_F32E);

/// Saves a picture of all screens in the PNG file at the path. Windows frees what this takes when the program ends,
/// which it does next.
pub fn Save(path: &str) -> Result<(), Box<dyn Error>> {
    // SAFETY: Each handle comes from the call before it, and the pointers go to variables that live until the end.
    unsafe {
        let (left, top) = (GetSystemMetrics(SM_XVIRTUALSCREEN), GetSystemMetrics(SM_YVIRTUALSCREEN));
        let (width, height) = (
            GetSystemMetrics(SM_CXVIRTUALSCREEN),
            GetSystemMetrics(SM_CYVIRTUALSCREEN),
        );
        let screen = GetDC(None);
        let canvas = CreateCompatibleDC(Some(screen));
        let pixels = CreateCompatibleBitmap(screen, width, height);
        let before = SelectObject(canvas, pixels.into());
        BitBlt(canvas, 0, 0, width, height, Some(screen), left, top, SRCCOPY)?;
        SelectObject(canvas, before);

        let input = GdiplusStartupInput {
            GdiplusVersion: 1,
            ..GdiplusStartupInput::default()
        };
        let mut token = 0;
        let mut picture = null_mut();
        Check(GdiplusStartup(&raw mut token, &raw const input, null_mut()))?;
        Check(GdipCreateBitmapFromHBITMAP(
            pixels,
            HPALETTE::default(),
            &raw mut picture,
        ))?;
        Check(GdipSaveImageToFile(
            picture.cast(),
            &HSTRING::from(path),
            &_png,
            null_mut(),
        ))?;
    }

    Ok(())
}

/// Gives an error for an answer of GDI+ that is one.
fn Check(answer: Status) -> io::Result<()> {
    if answer == Done {
        return Ok(());
    }

    Err(io::Error::other(format!("GDI+ failed with {}", answer.0)))
}