//! Tests of the files of the computer, on real ones in the temporary folder.

use crate::FileFault::FileFault;
use crate::IDisk::IDisk as _;
use crate::IFileLook::IFileLook as _;
use crate::SystemDisk::SystemDisk;
use std::env::{current_exe, temp_dir};
use std::error::Error;
#[cfg(windows)]
use std::fs::{File, OpenOptions};
#[cfg(unix)]
use std::fs::{Permissions, set_permissions};
use std::fs::{read, write};
#[cfg(unix)]
use std::io::{Write as _, pipe};
#[cfg(unix)]
use std::os::fd::AsRawFd as _;
#[cfg(unix)]
use std::os::unix::fs::PermissionsExt as _;
#[cfg(windows)]
use std::os::windows::fs::OpenOptionsExt as _;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio, id};
#[cfg(windows)]
use std::sync::mpsc::{RecvTimeoutError, channel};
#[cfg(windows)]
use std::thread;
#[cfg(windows)]
use std::time::{Duration, Instant};

/// The time for which a test holds a draft. A host that does not wait has failed by then.
#[cfg(windows)]
const _hold: Duration = Duration::from_millis(500);

/// The time in which a host that does not wait has to end, on a machine that can stand still for a moment. The wait
/// would take a minute.
#[cfg(windows)]
const _longestCall: Duration = Duration::from_secs(10);

/// Makes a folder with the name for the test.
fn NewFolder(name: &str) -> Result<PathBuf, Box<dyn Error>> {
    let folder = temp_dir().join(format!("{name}-{}", id()));
    SystemDisk.MakeFolder(&folder)?;
    Ok(folder)
}

/// The name of the reason why the app cannot open the file, or none when it can.
fn FaultOf(path: &Path) -> Result<Option<&'static str>, Box<dyn Error>> {
    SystemDisk.TryFile(path).err().map(FileFault::Name).transpose()
}

/// Whether the error log says why the app cannot read the file, which the user then does not read as missing.
#[cfg(unix)]
fn IsUnread(path: &Path) -> bool {
    let start = format!("The app cannot read {}: ", path.display());
    FaultOf(path).is_err_and(|failure| failure.to_string().starts_with(&start))
}

/// Opens the file as a virus scanner does, so that others can read and write it but not remove or rename it.
#[cfg(windows)]
fn Hold(path: &Path) -> Result<File, Box<dyn Error>> {
    let sharedReadAndWrite = 3;
    Ok(OpenOptions::new()
        .read(true)
        .share_mode(sharedReadAndWrite)
        .open(path)?)
}

/// The user reads the right reason for each path that is no file. A path counts as missing when a file stands where its
/// folder should be, and when it does not start at the root, although it leads to this file here.
#[test]
fn EachPathThatIsNoFileHasItsReason() -> Result<(), Box<dyn Error>> {
    let folder = NewFolder("file-faults")?;
    let file = folder.join("file");
    write(&file, "x")?;
    assert_eq!(FaultOf(&file)?, None);
    assert_eq!(FaultOf(&folder)?, Some("Folder"));
    assert!(Path::new(file!()).is_file());
    let missing = [folder.join("none"), file.join("none"), file!().into()];
    assert!(missing.iter().all(|path| matches!(FaultOf(path), Ok(Some("Missing")))));
    SystemDisk.RemoveFolder(&folder)
}

/// A file that the user may not read is not missing.
#[cfg(unix)]
#[test]
fn AFileWithoutPermissionIsNotMissing() -> Result<(), Box<dyn Error>> {
    let folder = NewFolder("closed-file")?;
    let file = folder.join("file");
    write(&file, "x")?;
    set_permissions(&file, Permissions::from_mode(0))?;
    assert!(IsUnread(&file));
    SystemDisk.RemoveFolder(&folder)
}

/// A pipe is not missing and no file either, also when something can be read from it.
#[cfg(unix)]
#[test]
fn APipeIsNotMissing() -> Result<(), Box<dyn Error>> {
    let (reader, mut writer) = pipe()?;
    writer.write_all(b"x")?;
    assert!(IsUnread(Path::new(&format!("/dev/fd/{}", reader.as_raw_fd()))));
    Ok(())
}

/// The user reads which path the app cannot write to, whether it makes a folder, writes a program or gives it its name.
#[test]
fn APathThatCannotBeWrittenIsNamed() -> Result<(), Box<dyn Error>> {
    let folder = NewFolder("folder-in-a-file")?;
    let file = folder.join("file");
    write(&file, "x")?;
    let inner = file.join("inner");
    let start = format!("The app cannot write to {}: ", inner.display());
    let results = [
        ("MakeFolder", SystemDisk.MakeFolder(&inner)),
        ("WriteProgram", SystemDisk.WriteProgram(&inner, b"x")),
        ("Rename", SystemDisk.Rename(&folder.join("none"), &inner)),
    ];
    results.into_iter().for_each(|(step, result)| {
        let text = result.map_or_else(|failure| failure.to_string(), |()| "No error came.".to_owned());
        assert!(text.starts_with(&start), "{step}: {text}");
    });
    SystemDisk.RemoveFolder(&folder)
}

/// The system can start a program that the host wrote and renamed. The program here is that of the tests.
#[test]
fn AWrittenProgramStarts() -> Result<(), Box<dyn Error>> {
    let folder = NewFolder("written-program")?;
    let (draft, program) = (folder.join("draft"), folder.join("program.exe"));
    SystemDisk.WriteProgram(&draft, &read(current_exe()?)?)?;
    SystemDisk.Rename(&draft, &program)?;
    assert_eq!(SystemDisk.PathsIn(&folder)?, [program.as_path()]);
    assert!(
        Command::new(&program)
            .arg("--list")
            .stdout(Stdio::null())
            .status()?
            .success()
    );
    SystemDisk.RemoveFolder(&folder)
}

/// The host writes no program over a file that is there.
#[test]
fn AWrittenProgramReplacesNoFile() -> Result<(), Box<dyn Error>> {
    let folder = NewFolder("present-program")?;
    let file = folder.join("file");
    write(&file, "present")?;
    assert!(SystemDisk.WriteProgram(&file, b"new").is_err());
    assert_eq!(read(&file)?, b"present");
    SystemDisk.RemoveFolder(&folder)
}

/// What is gone already counts as removed.
#[test]
fn AMissingFileOrFolderCountsAsRemoved() -> Result<(), Box<dyn Error>> {
    let folder = NewFolder("removed-files")?;
    let file = folder.join("file");
    write(&file, "x")?;
    assert!(SystemDisk.Remove(&file)?);
    assert!(SystemDisk.Remove(&file)?);
    assert!(!SystemDisk.Holds(&file));
    write(&file, "x")?;
    SystemDisk.RemoveFolder(&folder)?;
    assert!(!SystemDisk.Holds(&folder));
    SystemDisk.RemoveFolder(&folder)
}

/// A file that a process holds open stays, and the host learns that. It can remove the file once the process ended.
#[cfg(windows)]
#[test]
fn AHeldFileStays() -> Result<(), Box<dyn Error>> {
    let folder = NewFolder("held-file")?;
    let file = folder.join("file");
    write(&file, "x")?;
    let held = Hold(&file)?;
    assert!(!SystemDisk.Remove(&file)?);
    assert!(SystemDisk.Holds(&file));
    drop(held);
    assert!(SystemDisk.Remove(&file)?);
    SystemDisk.RemoveFolder(&folder)
}

/// A new program that a virus scanner holds gets its name once the scanner is done.
#[cfg(windows)]
#[test]
fn AHeldDraftGetsItsNameLater() -> Result<(), Box<dyn Error>> {
    let folder = NewFolder("scanned-draft")?;
    let (draft, program) = (folder.join("draft"), folder.join("program"));
    write(&draft, "x")?;
    let held = Hold(&draft)?;
    let (sender, ended) = channel();
    let target = program.clone();
    thread::spawn(move || {
        sender.send(
            SystemDisk
                .Rename(&draft, &target)
                .map_err(|failure| failure.to_string()),
        )
    });
    assert_eq!(ended.recv_timeout(_hold), Err(RecvTimeoutError::Timeout));
    drop(held);
    ended.recv()??;
    assert!(SystemDisk.Holds(&program));
    SystemDisk.RemoveFolder(&folder)
}

/// The host does not wait for a held draft when the program is there already.
#[cfg(windows)]
#[test]
fn AHeldDraftGivesWayToAProgramThatIsThere() -> Result<(), Box<dyn Error>> {
    let folder = NewFolder("late-draft")?;
    let (draft, program) = (folder.join("draft"), folder.join("program"));
    write(&draft, "x")?;
    write(&program, "present")?;
    let held = Hold(&draft)?;
    let start = Instant::now();
    assert!(SystemDisk.Rename(&draft, &program).is_err());
    assert!(start.elapsed() < _longestCall);
    assert_eq!(read(&program)?, b"present");
    drop(held);
    SystemDisk.RemoveFolder(&folder)
}