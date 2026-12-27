//! The computer's files through the system.

use crate::FileFault::FileFault;
use crate::IDisk::IDisk;
use crate::IFileLook::IFileLook;
use std::error::Error;
use std::fmt::Display;
use std::fs::{File, OpenOptions, create_dir_all, metadata, read_dir, remove_dir_all, remove_file, rename};
use std::io::{self, ErrorKind, Read as _, Write as _, copy, sink};
#[cfg(unix)]
use std::os::unix::fs::OpenOptionsExt as _;
use std::path::{Path, PathBuf};
use std::thread;
use std::time::{Duration, Instant};

/// The error of Windows for a file that a process holds open and shares with nobody who removes it.
const _sharingViolation: i32 = 32;

/// The errors of Windows for a file that another program holds and that gets another name.
const _held: [i32; 2] = [5, _sharingViolation];

/// The time for which another program may hold such a file. A virus scanner holds a new program for some seconds.
const _longestHold: Duration = Duration::from_secs(60);

/// The time between two tries to give such a file its name.
const _pause: Duration = Duration::from_millis(100);

/// The permissions of a program on Linux and macOS: its owner may change it, and everyone may start it.
#[cfg(unix)]
const _programMode: u32 = 0o755;

/// What the system says of the path of a file that does not exist: that its end or a folder in it is missing, or that a
/// file stands in the place of such a folder.
const _noFile: [ErrorKind; 2] = [ErrorKind::NotFound, ErrorKind::NotADirectory];

/// What else the system says of a path at which the app finds no file: that no file may have such a name, or that the
/// network or the computer that holds the file is out of reach or does not answer in time.
const _outOfReach: [ErrorKind; 6] = [
    ErrorKind::InvalidFilename,
    ErrorKind::InvalidInput,
    ErrorKind::NetworkDown,
    ErrorKind::NetworkUnreachable,
    ErrorKind::HostUnreachable,
    ErrorKind::TimedOut,
];

/// The files of the computer, which the system makes and removes.
pub(crate) struct SystemDisk;

/// What the user reads when the system does not let the app write to the path. The failure itself does not name it.
fn NotWritten(path: &Path, failure: &io::Error) -> String {
    format!("The app cannot write to {}: {failure}", path.display())
}

/// What the error log says when the system does not let the app remove what has the path.
fn NotRemoved(path: &Path, failure: &io::Error) -> String {
    format!("The app cannot remove {}: {failure}", path.display())
}

/// What the error log says when the app cannot read what has the path.
fn NotRead(path: &Path, reason: impl Display) -> FileFault {
    FileFault::Unopened(format!("The app cannot read {}: {reason}", path.display()))
}

/// The fault that the system told when it did not open or read the file with the path.
fn FaultOf(path: &Path, failure: &io::Error) -> FileFault {
    let kind = failure.kind();

    if _noFile.contains(&kind) || _outOfReach.contains(&kind) {
        FileFault::Missing
    } else {
        NotRead(path, failure)
    }
}

impl IFileLook for SystemDisk {
    /// Opens nothing but a file, because the open of a pipe waits for its other end.
    fn TryFile(&self, path: &Path) -> Result<(), FileFault> {
        if !path.is_absolute() {
            return Err(FileFault::Missing);
        }

        let found = metadata(path).map_err(|failure| FaultOf(path, &failure))?;

        if found.is_dir() {
            return Err(FileFault::Folder);
        }

        if !found.is_file() {
            return Err(NotRead(path, "it is neither a file nor a folder"));
        }

        let read = File::open(path).and_then(|file| copy(&mut file.take(1), &mut sink()));
        read.map_err(|failure| FaultOf(path, &failure))?;
        Ok(())
    }

    /// Asks the system for the path.
    fn IsFolder(&self, path: &Path) -> bool {
        path.is_dir()
    }
}

impl IDisk for SystemDisk {
    /// Makes the folders through the system. The error is what the user reads.
    fn MakeFolder(&self, path: &Path) -> Result<(), Box<dyn Error>> {
        create_dir_all(path).map_err(|failure| NotWritten(path, &failure))?;
        Ok(())
    }

    /// Removes the file through the system. Returns true for a file that did not exist.
    fn Remove(&self, path: &Path) -> Result<bool, Box<dyn Error>> {
        match remove_file(path) {
            Ok(()) => Ok(true),
            Err(failure) if _noFile.contains(&failure.kind()) => Ok(true),
            Err(failure) if failure.raw_os_error() == Some(_sharingViolation) => Ok(false),
            Err(failure) => Err(NotRemoved(path, &failure).into()),
        }
    }

    /// Removes the folder through the system.
    fn RemoveFolder(&self, path: &Path) -> Result<(), Box<dyn Error>> {
        match remove_dir_all(path) {
            Ok(()) => Ok(()),
            Err(failure) if _noFile.contains(&failure.kind()) => Ok(()),
            Err(failure) => Err(NotRemoved(path, &failure).into()),
        }
    }

    /// Asks the system for the path. A path that it does not let the app see counts as free.
    fn Holds(&self, path: &Path) -> bool {
        path.exists()
    }

    /// Reads the folder through the system.
    fn PathsIn(&self, path: &Path) -> Result<Vec<PathBuf>, Box<dyn Error>> {
        read_dir(path)?.map(|entry| Ok(entry?.path())).collect()
    }

    /// Writes the file through the system, which lets others read it meanwhile.
    fn WriteProgram(&self, path: &Path, program: &[u8]) -> Result<(), Box<dyn Error>> {
        let mut options = OpenOptions::new();
        options.write(true).create_new(true);
        #[cfg(unix)]
        options.mode(_programMode);
        let written = options.open(path).and_then(|mut file| file.write_all(program));
        written.map_err(|failure| NotWritten(path, &failure))?;
        Ok(())
    }

    /// Renames the file through the system, which does that in one step.
    fn Rename(&self, path: &Path, target: &Path) -> Result<(), Box<dyn Error>> {
        let end = Instant::now() + _longestHold;

        while let Err(failure) = rename(path, target) {
            let isHeld = cfg!(windows) && failure.raw_os_error().is_some_and(|code| _held.contains(&code));

            if !isHeld || self.Holds(target) || Instant::now() > end {
                return Err(NotWritten(target, &failure).into());
            }

            thread::sleep(_pause);
        }

        Ok(())
    }
}