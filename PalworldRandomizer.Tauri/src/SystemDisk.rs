//! The computer's files through the system.

use crate::IDisk::IDisk;
use std::error::Error;
use std::fs::{OpenOptions, create_dir_all, read_dir, remove_dir_all, remove_file, rename};
use std::io::{self, ErrorKind, Write as _};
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
    fn FoldersIn(&self, path: &Path) -> Result<Vec<PathBuf>, Box<dyn Error>> {
        let paths = read_dir(path)?
            .map(|entry| Ok(entry?.path()))
            .collect::<io::Result<Vec<_>>>()?;
        Ok(paths.into_iter().filter(|path| path.is_dir()).collect())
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