//! The file of the app's program. The exe carries the program, and the system can start it only from a folder.

use crate::IDisk::IDisk;
use std::error::Error;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};
use tauri::{AppHandle, Manager};
use tauri_plugin_log::log::error;

/// The folder among the files of the page that holds the program. The build names a folder in it after the content of
/// the program, so that an old and a new version of the app run side by side.
const _carried: &str = "/Program/";

/// The folder in the app's data folder with a folder for each version of the program.
const _versions: &str = "Program";

/// Where the program lies in the exe, and where its file goes.
struct Place {
    /// The path of the program among the files of the page.
    _source: String,

    /// The folder with a folder for each version.
    _versions: PathBuf,

    /// The folder of this version.
    _folder: PathBuf,

    /// The name of the file.
    _name: String,
}

/// Finds the program that the exe carries.
fn FindPlace(app: &AppHandle) -> Result<Place, Box<dyn Error>> {
    let versions = app.path().app_local_data_dir()?.join(_versions);
    let assets = app.asset_resolver();
    let place = assets.iter().find_map(|(source, _)| {
        let (version, name) = source.strip_prefix(_carried)?.split_once('/')?;
        Some(Place {
            _source: source.to_string(),
            _versions: versions.clone(),
            _folder: versions.join(version),
            _name: name.to_owned(),
        })
    });
    place.ok_or_else(|| "The app carries no program.".into())
}

/// Writes the program under another name and gives the file its own once it is complete. Windows refuses that when
/// another copy of the app already runs the program from there, and then that file serves both.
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

/// Writes the file when it is missing. Returns the path that the file of each other version of the app has or had.
pub(crate) fn Provide(app: &AppHandle, disk: &impl IDisk) -> Result<Vec<PathBuf>, Box<dyn Error>> {
    let place = FindPlace(app)?;
    let path = place._folder.join(&place._name);

    if !disk.Holds(&path) {
        let program = app
            .asset_resolver()
            .get(place._source)
            .ok_or("The app cannot unpack its program.")?;
        disk.MakeFolder(&place._folder)?;
        Save(disk, &program.bytes, &path)?;
    }

    let folders = disk.FoldersIn(&place._versions)?.into_iter();
    Ok(folders
        .map(|folder| folder.join(&place._name))
        .filter(|other| *other != path)
        .collect())
}

/// Removes the folder of the file with everything in it, also what a failed write left there.
pub(crate) fn Remove(app: &AppHandle, disk: &impl IDisk) -> Result<(), Box<dyn Error>> {
    disk.RemoveFolder(&FindPlace(app)?._folder)
}