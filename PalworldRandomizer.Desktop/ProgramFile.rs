//! The file of the app's program. The published exe carries it, and the system can start it only from a folder.

use crate::ICarriedFiles::ICarriedFiles;
use crate::IDisk::IDisk;
use std::error::Error;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};
use tauri_plugin_log::log::error;

/// The folder of the program among the files of the page and in the app's data folder. The build names a folder in it
/// after the content of the program, so that an old and a new version of the app run side by side.
const _programFolder: &str = "Program";

/// Finds the program that the exe carries. Returns the name of the folder of its version and that of its file. The exe
/// that a build puts beside the program carries none, because its page starts the program there.
fn FindProgram(app: &impl ICarriedFiles) -> Option<(String, String)> {
    let carried = format!("/{_programFolder}/");
    app.Paths().iter().find_map(|path| {
        let (version, name) = path.strip_prefix(&carried)?.split_once('/')?;
        Some((version.to_owned(), name.to_owned()))
    })
}

/// The folder in the app's data folder with a folder for each version of the program, and the one of the version in it.
fn Folders(data: &Path, version: &str) -> (PathBuf, PathBuf) {
    let versions = data.join(_programFolder);
    let folder = versions.join(version);
    (versions, folder)
}

/// Writes the program under another name and gives the file its own once it is complete. Windows refuses that when
/// another copy of the app already runs the program from there, and then that file serves both. A draft that another
/// program still holds then stays without an entry in the log, because the next version of the app removes its folder.
fn Save(disk: &impl IDisk, program: &[u8], path: &Path) -> Result<(), Box<dyn Error>> {
    let time = SystemTime::now().duration_since(UNIX_EPOCH)?.as_nanos();
    let draft = path.with_added_extension(time.to_string());
    disk.WriteProgram(&draft, program)?;

    if let Err(failure) = disk.Rename(&draft, path) {
        if !disk.Holds(path) {
            return Err(failure);
        }

        if let Err(failure) = disk.Remove(&draft) {
            error!("{failure}");
        }
    }

    Ok(())
}

/// Writes the file into the app's data folder when it is missing there. Returns the path that the file of each other
/// version of the app has or had. Does nothing when the exe carries no program.
pub(crate) fn Provide(
    app: &impl ICarriedFiles,
    disk: &impl IDisk,
    data: &Path,
) -> Result<Vec<PathBuf>, Box<dyn Error>> {
    let Some((version, name)) = FindProgram(app) else {
        return Ok(Vec::new());
    };

    let (versions, folder) = Folders(data, &version);
    let path = folder.join(&name);

    if !disk.Holds(&path) {
        let program = app.Unpack(&format!("/{_programFolder}/{version}/{name}"))?;
        disk.MakeFolder(&folder)?;
        Save(disk, &program, &path)?;
    }

    let others = disk.PathsIn(&versions)?.into_iter();
    Ok(others
        .map(|other| other.join(&name))
        .filter(|other| *other != path)
        .collect())
}

/// Removes the folder of the file in the app's data folder with everything in it, also what a failed write left there.
/// Does nothing when the exe carries no program.
pub(crate) fn Remove(app: &impl ICarriedFiles, disk: &impl IDisk, data: &Path) -> Result<(), Box<dyn Error>> {
    let Some((version, _)) = FindProgram(app) else {
        return Ok(());
    };

    let (_, folder) = Folders(data, &version);
    disk.RemoveFolder(&folder)
}