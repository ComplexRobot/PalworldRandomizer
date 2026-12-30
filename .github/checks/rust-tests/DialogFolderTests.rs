//! Tests of the folder in which the dialog for a file starts.

use crate::DialogFolder::FindFolder;
use crate::FileFault::FileFault;
use crate::IFileLook::IFileLook;
use std::ops::Range;
use std::path::Path;
use std::sync::mpsc::{Receiver, Sender, channel};
use std::time::{Duration, Instant};

/// The time for which a drive that does not answer may hold the dialog up. The host waits for a second, and the upper
/// end leaves room for a machine that stands still for a moment.
const _delay: Range<Duration> = Duration::from_secs(1)..Duration::from_secs(10);

/// A drive with one folder.
struct Drive {
    /// The path of the folder.
    _folder: &'static str,

    /// What the drive waits for before it answers, if anything.
    _release: Option<Receiver<()>>,
}

impl IFileLook for Drive {
    /// No test asks this.
    fn TryFile(&self, path: &Path) -> Result<(), FileFault> {
        Err(FileFault::Unopened(path.display().to_string()))
    }

    /// Answers once the drive may.
    fn IsFolder(&self, path: &Path) -> bool {
        self._release.iter().for_each(|release| release.iter().for_each(drop));
        path == Path::new(self._folder)
    }
}

/// The dialog starts at the present file, or in the present path when that is a folder.
#[test]
fn TheDialogStartsAtThePresentFile() {
    let starts = [("/a", "/a/file"), ("/a/b", "/a/b"), ("/a", "/a/b/file")].map(|(folder, present)| {
        let drive = Drive {
            _folder: folder,
            _release: None,
        };
        FindFolder(drive, present.into())
    });
    assert_eq!(starts, [Some("/a".into()), Some("/a/b".into()), None]);
}

/// A drive that does not answer holds the dialog up for a second and no longer.
#[test]
fn ADriveThatDoesNotAnswerLeavesTheDialogWithoutAFolder() {
    let (release, wait): (Sender<()>, _) = channel();
    let drive = Drive {
        _folder: "/a",
        _release: Some(wait),
    };
    let start = Instant::now();
    assert_eq!(FindFolder(drive, "/a/file".into()), None);
    assert!(_delay.contains(&start.elapsed()));
    drop(release);
}