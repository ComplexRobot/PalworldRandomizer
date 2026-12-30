//! Tests of the folder that the web view of a start gets.

use crate::IDisk::IDisk as _;
use crate::MadeUpDisk::MadeUpDisk;
use crate::WebViewFolder::FreeFolder;
use std::error::Error;
use std::path::{Path, PathBuf};

/// The folder with the numbered folders.
const _folders: &str = "/data";

/// The file that a browser process holds open in the folder with the number.
fn LockOf(number: u32) -> PathBuf {
    Path::new(_folders).join(number.to_string()).join("EBWebView/lockfile")
}

/// The folder that a start gets while browser processes hold the first folders, and the system denies the others.
fn FolderWith(held: &[u32], locked: &[u32]) -> Result<PathBuf, Box<dyn Error>> {
    let disk = MadeUpDisk {
        _held: held.iter().copied().map(LockOf).collect(),
        _locked: locked.iter().copied().map(LockOf).collect(),
        ..MadeUpDisk::default()
    };
    let folder = FreeFolder(&disk, Path::new(_folders))?;
    // Only on Windows does no web view open without its folder.
    assert_eq!(disk.Holds(&folder), cfg!(windows));
    Ok(folder)
}

/// A second window of the app gets a folder of its own, since a web view that joins another one may not open.
#[test]
fn EachStartGetsTheFirstFolderThatNoBrowserHolds() -> Result<(), Box<dyn Error>> {
    assert_eq!(FolderWith(&[], &[])?, Path::new("/data/1"));
    assert_eq!(FolderWith(&[1, 2], &[])?, Path::new("/data/3"));
    Ok(())
}

/// One folder that the system denies does not end the start, and a second one does and is named.
#[test]
fn OnlyASecondDeniedFolderEndsTheStart() -> Result<(), Box<dyn Error>> {
    assert_eq!(FolderWith(&[2], &[1])?, Path::new("/data/3"));
    let failure = FolderWith(&[2], &[1, 3]).err().ok_or("The start went on.")?;
    assert_eq!(failure.to_string(), format!("{} is locked", LockOf(3).display()));
    Ok(())
}

/// On Windows, where no web view opens without its folder, one that cannot be made ends the start and is named.
#[cfg(windows)]
#[test]
fn AFolderThatCannotBeMadeEndsTheStart() -> Result<(), Box<dyn Error>> {
    let folders = Path::new(_folders);
    let disk = MadeUpDisk::With(&[(_folders, "a file")]);
    let failure = FreeFolder(&disk, folders).err().ok_or("The start went on.")?;
    let first = folders.join("1");
    assert_eq!(failure.to_string(), format!("{} cannot be a folder", first.display()));
    Ok(())
}