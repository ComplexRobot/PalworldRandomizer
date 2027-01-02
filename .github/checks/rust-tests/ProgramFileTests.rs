//! Tests of the file of the app's program, which the exe carries.

use crate::MadeUpDisk::MadeUpDisk;
use crate::MadeUpExe::MadeUpExe;
use crate::ProgramFile::{Provide, Remove};
use std::error::Error;
use std::path::{Path, PathBuf};

/// An exe that carries the second version of the program.
const _exe: MadeUpExe = MadeUpExe {
    _files: &["/index.html", "/Program/v2/App"],
    _isDamaged: false,
};

/// The app's data folder.
const _data: &str = "/data";

/// The path of the program of the first version.
const _old: &str = "/data/Program/v1/App";

/// The path of the program that the exe carries.
const _present: &str = "/data/Program/v2/App";

/// The files with their contents, as the disk lists them.
fn Listed(files: &[(&str, &str)]) -> Vec<(PathBuf, String)> {
    MadeUpDisk::With(files).List()
}

/// The first start of a version writes its program whole, and tells the page the program of the version before it.
#[test]
fn AMissingProgramIsWrittenBesideTheOldOne() -> Result<(), Box<dyn Error>> {
    let disk = MadeUpDisk::With(&[(_old, "old")]);
    assert_eq!(Provide(&_exe, &disk, Path::new(_data))?, [Path::new(_old)]);
    assert_eq!(disk.List(), Listed(&[(_old, "old"), (_present, "new")]));
    Ok(())
}

/// A program that is there already stays, because another copy of the app may run it.
#[test]
fn AProgramThatIsThereStays() -> Result<(), Box<dyn Error>> {
    let disk = MadeUpDisk::With(&[(_present, "running")]);
    assert!(Provide(&_exe, &disk, Path::new(_data))?.is_empty());
    assert_eq!(disk.List(), Listed(&[(_present, "running")]));
    Ok(())
}

/// When another copy of the app writes the program at the same moment, its file serves both, and no draft stays.
#[test]
fn TwoCopiesThatStartTogetherShareOneProgram() -> Result<(), Box<dyn Error>> {
    let disk = MadeUpDisk {
        _otherProgram: Some(b"other".to_vec()),
        _refusesRename: true,
        ..MadeUpDisk::default()
    };
    Provide(&_exe, &disk, Path::new(_data))?;
    assert_eq!(disk.List(), Listed(&[(_present, "other")]));
    Ok(())
}

/// A program that cannot get its name fails the start.
#[test]
fn AProgramThatCannotGetItsNameIsAnError() {
    let disk = MadeUpDisk {
        _refusesRename: true,
        ..MadeUpDisk::default()
    };
    assert!(Provide(&_exe, &disk, Path::new(_data)).is_err());
}

/// A draft that the system does not let the host remove does not end the start.
#[test]
fn ADraftThatStaysDoesNotEndTheStart() -> Result<(), Box<dyn Error>> {
    let disk = MadeUpDisk {
        _otherProgram: Some(b"other".to_vec()),
        _refusesRename: true,
        _locked: vec!["/data/Program/v2".into()],
        ..MadeUpDisk::default()
    };
    Provide(&_exe, &disk, Path::new(_data))?;
    let contents: Vec<_> = disk.List().into_iter().map(|(_, content)| content).collect();
    assert_eq!(contents, ["other", "new"]);
    Ok(())
}

/// The page hears why the program cannot be unpacked or written, and no half program gets the name of the whole one.
#[test]
fn AFailedProgramIsToldAndGetsNoName() {
    let damaged = MadeUpExe {
        _isDamaged: true,
        .._exe
    };
    let full = MadeUpDisk {
        _isFull: true,
        ..MadeUpDisk::default()
    };
    let cases = [
        (&damaged, MadeUpDisk::default(), "the exe is damaged"),
        (&_exe, full, "no space is left for "),
    ];
    cases.iter().for_each(|(exe, disk, reason)| {
        let failure = Provide(*exe, disk, Path::new(_data))
            .err()
            .map(|failure| failure.to_string());
        assert!(failure.is_some_and(|text| text.starts_with(reason)), "{reason}");
        assert!(
            disk.List().iter().all(|(path, _)| path != Path::new(_present)),
            "{reason}"
        );
    });
}

/// The exe that a build puts beside the program carries none, and then the host writes and removes nothing.
#[test]
fn AnExeWithoutAProgramTouchesNoFile() -> Result<(), Box<dyn Error>> {
    let exe = MadeUpExe {
        _files: &["/index.html"],
        .._exe
    };
    let disk = MadeUpDisk::With(&[(_present, "other")]);
    assert!(Provide(&exe, &disk, Path::new(_data))?.is_empty());
    Remove(&exe, &disk, Path::new(_data))?;
    assert_eq!(disk.List(), Listed(&[(_present, "other")]));
    Ok(())
}

/// The removal of a damaged program takes its drafts too, and leaves the other versions.
#[test]
fn ARemovedProgramLeavesTheOtherVersions() -> Result<(), Box<dyn Error>> {
    let disk = MadeUpDisk::With(&[(_old, "old"), (_present, "new"), ("/data/Program/v2/App.1", "ne")]);
    Remove(&_exe, &disk, Path::new(_data))?;
    assert_eq!(disk.List(), Listed(&[(_old, "old")]));
    Ok(())
}

/// The host learns which folder of a program it cannot remove.
#[test]
fn AProgramThatCannotBeRemovedIsAnError() -> Result<(), Box<dyn Error>> {
    let data = Path::new(_data);
    let disk = MadeUpDisk {
        _locked: vec![_present.into()],
        ..MadeUpDisk::With(&[(_present, "running")])
    };
    let failure = Remove(&_exe, &disk, data).err().ok_or("The removal passed.")?;
    let folder = data.join("Program").join("v2");
    assert_eq!(failure.to_string(), format!("{} is locked", folder.display()));
    Ok(())
}