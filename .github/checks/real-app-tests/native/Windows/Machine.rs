//! What belongs to the whole machine: the scale of the display, the contrast theme, and a held file.

use crate::Windows::Window::TextIn;
use std::fs::{File, OpenOptions};
use std::io::{self, Error, ErrorKind};
use std::os::windows::fs::OpenOptionsExt as _;
use std::path::Path;
use std::time::{Duration, Instant};
use windows::Win32::Devices::Display::{
    DISPLAYCONFIG_DEVICE_INFO_HEADER, DISPLAYCONFIG_DEVICE_INFO_TYPE, DISPLAYCONFIG_MODE_INFO, DISPLAYCONFIG_PATH_INFO,
    DisplayConfigGetDeviceInfo, DisplayConfigSetDeviceInfo, QDC_ONLY_ACTIVE_PATHS, QueryDisplayConfig,
};
use windows::Win32::Foundation::WIN32_ERROR;
use windows::Win32::Storage::FileSystem::{
    FILE_SHARE_READ, FILE_SHARE_WRITE, FindClose, FindFirstFileW, WIN32_FIND_DATAW,
};
use windows::Win32::UI::Accessibility::{HCF_AVAILABLE, HCF_HIGHCONTRASTON, HIGHCONTRASTW, HIGHCONTRASTW_FLAGS};
use windows::Win32::UI::WindowsAndMessaging::{
    SPI_SETDRAGFULLWINDOWS, SPI_SETHIGHCONTRAST, SPIF_SENDCHANGE, SYSTEM_PARAMETERS_INFO_UPDATE_FLAGS,
    SystemParametersInfoW,
};
use windows::core::{HSTRING, PWSTR, Result};

/// The packet through which the settings of Windows read the scale of a display. Microsoft documents neither this nor
/// the next one.
const _readScale: DISPLAYCONFIG_DEVICE_INFO_TYPE = DISPLAYCONFIG_DEVICE_INFO_TYPE(-3);

/// The packet that sets the scale.
const _setScale: DISPLAYCONFIG_DEVICE_INFO_TYPE = DISPLAYCONFIG_DEVICE_INFO_TYPE(-4);

/// The most active displays.
const _pathLimit: usize = 8;

/// The most modes of the displays.
const _modeLimit: usize = 32;

/// The longest wait for a file to hold.
const _fileWait: Duration = Duration::from_secs(20);

/// What Windows tells of the scale of a display.
#[repr(C)]
struct ReadScale {
    /// Which display it is about.
    pub Header: DISPLAYCONFIG_DEVICE_INFO_HEADER,
    /// The least, the present and the greatest scale, in steps from the one that Windows recommends.
    pub Steps: [i32; 3],
}

/// The scale that a display gets.
#[repr(C)]
struct SetScale {
    /// Which display it is about.
    pub Header: DISPLAYCONFIG_DEVICE_INFO_HEADER,
    /// The scale, in steps from the one that Windows recommends.
    pub Step: i32,
}

/// Moves the window itself in a drag, as Windows for users does. Windows Server moves only an outline until the
/// release.
pub(super) fn ShowWindowsInDrags() -> Result<()> {
    // SAFETY: This setting takes a truth value and no data.
    unsafe { SystemParametersInfoW(SPI_SETDRAGFULLWINDOWS, 1, None, SYSTEM_PARAMETERS_INFO_UPDATE_FLAGS(0)) }
}

/// Turns the contrast theme on or off.
pub(super) fn SetContrast(isOn: bool) -> Result<()> {
    let size = size_of::<HIGHCONTRASTW>() as u32;
    let mut name: Vec<u16> = "High Contrast Black\0".encode_utf16().collect();
    let mut theme = HIGHCONTRASTW {
        cbSize: size,
        dwFlags: HCF_AVAILABLE
            | if isOn {
                HCF_HIGHCONTRASTON
            } else {
                HIGHCONTRASTW_FLAGS(0)
            },
        lpszDefaultScheme: PWSTR(name.as_mut_ptr()),
    };

    // SAFETY: The theme and its name live during the call.
    unsafe {
        SystemParametersInfoW(
            SPI_SETHIGHCONTRAST,
            size,
            Some((&raw mut theme).cast()),
            SPIF_SENDCHANGE,
        )
    }
}

/// Sets the scale of the first active display, in steps from the one that Windows recommends, and gives the step
/// before.
pub(super) fn SetScaleOfDisplay(step: i32) -> Result<i32> {
    let (mut pathCount, mut modeCount) = (_pathLimit as u32, _modeLimit as u32);
    let mut paths = [DISPLAYCONFIG_PATH_INFO::default(); _pathLimit];
    let mut modes = [DISPLAYCONFIG_MODE_INFO::default(); _modeLimit];

    // SAFETY: The counts are those of the lists.
    unsafe {
        let (paths, modes) = (paths.as_mut_ptr(), modes.as_mut_ptr());
        QueryDisplayConfig(
            QDC_ONLY_ACTIVE_PATHS,
            &raw mut pathCount,
            paths,
            &raw mut modeCount,
            modes,
            None,
        )
        .ok()?;
    }

    let [DISPLAYCONFIG_PATH_INFO { sourceInfo: source, .. }, ..] = paths;
    let headerOf = |kind, size: usize| DISPLAYCONFIG_DEVICE_INFO_HEADER {
        r#type: kind,
        size: size as u32,
        adapterId: source.adapterId,
        id: source.id,
    };
    let mut present = ReadScale {
        Header: headerOf(_readScale, size_of::<ReadScale>()),
        Steps: [0_i32; 3],
    };
    let change = SetScale {
        Header: headerOf(_setScale, size_of::<SetScale>()),
        Step: step,
    };

    // SAFETY: Each header is the first part of a packet of the size that it names.
    unsafe {
        WIN32_ERROR(DisplayConfigGetDeviceInfo((&raw mut present).cast()) as u32).ok()?;
        WIN32_ERROR(DisplayConfigSetDeviceInfo((&raw const change).cast()) as u32).ok()?;
    }

    let [_, before, _] = present.Steps;
    Ok(before)
}

/// Opens the first file that the pattern finds, for which it waits, so that no program can rename or remove the file,
/// and gives its name. The file has to last at the pattern only for a moment, so nothing waits between two looks.
pub(super) fn HoldFile(pattern: &str) -> io::Result<(File, String)> {
    let folder = Path::new(pattern).parent().unwrap_or(Path::new(""));
    let wide = HSTRING::from(pattern);
    let end = Instant::now() + _fileWait;

    while Instant::now() < end {
        let held = FirstFile(&wide).and_then(|name| {
            let sharing = FILE_SHARE_READ | FILE_SHARE_WRITE;
            let file = OpenOptions::new()
                .read(true)
                .share_mode(sharing.0)
                .open(folder.join(&name));
            Some((file.ok()?, name))
        });

        if let Some(held) = held {
            return Ok(held);
        }
    }

    Err(Error::new(ErrorKind::NotFound, "No file to hold came."))
}

/// The name of the first file that the pattern finds.
fn FirstFile(pattern: &HSTRING) -> Option<String> {
    let mut found = WIN32_FIND_DATAW::default();

    // SAFETY: The function writes into the variable alone, and the search ends right after it.
    unsafe {
        let search = FindFirstFileW(pattern, &raw mut found).ok()?;
        FindClose(search).ok()?;
    }

    let length = found.cFileName.iter().position(|&letter| letter == 0)?;
    Some(TextIn(&found.cFileName, length))
}