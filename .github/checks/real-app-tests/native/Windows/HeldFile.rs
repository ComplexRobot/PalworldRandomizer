//! A file that no program can rename or remove.

use crate::Windows::Text::TextToZero;
use std::fs::{File, OpenOptions};
use std::io::{Error, Result};
use std::os::windows::fs::OpenOptionsExt as _;
use std::path::Path;
use std::time::{Duration, Instant};
use windows::Win32::Storage::FileSystem::{
    FILE_SHARE_READ, FILE_SHARE_WRITE, FindClose, FindFirstFileW, WIN32_FIND_DATAW,
};
use windows::core::HSTRING;

/// The longest wait for a file to hold.
const _limit: Duration = Duration::from_secs(20);

/// Opens the first file that the pattern finds, for which it waits, so that no program can rename or remove the file,
/// and gives its name. The file has to last at the pattern only for a moment, so nothing waits between two looks.
pub(super) fn HoldFile(pattern: &str) -> Result<(File, String)> {
    let folder = Path::new(pattern).parent().unwrap_or(Path::new(""));
    let wide = HSTRING::from(pattern);
    let end = Instant::now() + _limit;

    loop {
        let held = FirstFile(&wide).and_then(|name| {
            let sharing = FILE_SHARE_READ | FILE_SHARE_WRITE;
            let file = OpenOptions::new()
                .read(true)
                .share_mode(sharing.0)
                .open(folder.join(&name))?;
            Ok((file, name))
        });

        if held.is_ok() || Instant::now() > end {
            return held.map_err(|failure| Error::new(failure.kind(), format!("No file to hold came: {failure}")));
        }
    }
}

/// The name of the first file that the pattern finds.
fn FirstFile(pattern: &HSTRING) -> Result<String> {
    let mut found = WIN32_FIND_DATAW::default();

    // SAFETY: The function writes into the variable alone, and the search ends right after it.
    unsafe {
        let search = FindFirstFileW(pattern, &raw mut found)?;
        FindClose(search)?;
    }

    Ok(TextToZero(&found.cFileName))
}