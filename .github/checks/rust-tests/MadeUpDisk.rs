//! A disk in memory, on which a test plans what other programs hold.

use crate::IDisk::IDisk;
use std::cell::RefCell;
use std::collections::{BTreeMap, BTreeSet};
use std::error::Error;
use std::path::{Path, PathBuf};

/// The files of a computer.
#[derive(Default)]
pub(crate) struct MadeUpDisk {
    /// The content of each file, by its path.
    pub(crate) _files: RefCell<BTreeMap<PathBuf, Vec<u8>>>,

    /// The folders that the host made.
    pub(crate) _folders: RefCell<Vec<PathBuf>>,

    /// The files that a process holds open.
    pub(crate) _held: Vec<PathBuf>,

    /// The files that the system does not let the host remove, or the folders of such files.
    pub(crate) _locked: Vec<PathBuf>,

    /// What another copy of the app writes to a path just before the host gives a file that path.
    pub(crate) _otherProgram: Option<Vec<u8>>,

    /// Whether the system refuses to give a file another path.
    pub(crate) _refusesRename: bool,

    /// Whether the disk is full after the first byte of a program.
    pub(crate) _isFull: bool,
}

impl MadeUpDisk {
    /// A disk with the files, each given by its path and content.
    pub(crate) fn With(files: &[(&str, &str)]) -> Self {
        let files = files
            .iter()
            .map(|(path, content)| (path.into(), content.as_bytes().to_vec()));
        Self {
            _files: RefCell::new(files.collect()),
            ..Self::default()
        }
    }

    /// The path and content of each file.
    pub(crate) fn List(&self) -> Vec<(PathBuf, String)> {
        let files = self._files.borrow();
        files
            .iter()
            .map(|(path, content)| (path.clone(), String::from_utf8_lossy(content).into_owned()))
            .collect()
    }
}

impl IDisk for MadeUpDisk {
    /// Notes the folder. Those above it count as made too. Fails when a file has the path of one of them.
    fn MakeFolder(&self, path: &Path) -> Result<(), Box<dyn Error>> {
        if self._files.borrow().keys().any(|file| path.starts_with(file)) {
            return Err(format!("{} cannot be a folder", path.display()).into());
        }

        self._folders.borrow_mut().push(path.to_path_buf());
        Ok(())
    }

    /// Removes the file as planned.
    fn Remove(&self, path: &Path) -> Result<bool, Box<dyn Error>> {
        if self._locked.iter().any(|locked| path.starts_with(locked)) {
            return Err(format!("{} is locked", path.display()).into());
        }

        let isHeld = self._held.iter().any(|held| held == path);

        if !isHeld {
            self._files.borrow_mut().remove(path);
        }

        Ok(!isHeld)
    }

    /// Removes the folder with each file and folder in it, or nothing when one of the files is locked.
    fn RemoveFolder(&self, path: &Path) -> Result<(), Box<dyn Error>> {
        let mut locked = self._locked.iter();

        if locked.any(|locked| locked.starts_with(path) || path.starts_with(locked)) {
            return Err(format!("{} is locked", path.display()).into());
        }

        self._files.borrow_mut().retain(|file, _| !file.starts_with(path));
        self._folders.borrow_mut().retain(|folder| !folder.starts_with(path));
        Ok(())
    }

    /// Whether a file or a folder has the path, or one in that folder.
    fn Holds(&self, path: &Path) -> bool {
        let isFolder = self._folders.borrow().iter().any(|folder| folder.starts_with(path));
        isFolder || self._files.borrow().keys().any(|file| file.starts_with(path))
    }

    /// The first part of each path below the folder.
    fn PathsIn(&self, path: &Path) -> Result<Vec<PathBuf>, Box<dyn Error>> {
        if !self.Holds(path) {
            return Err(format!("{} is missing", path.display()).into());
        }

        let files = self._files.borrow();
        let folders = self._folders.borrow();
        let inside = files
            .keys()
            .chain(folders.iter())
            .filter_map(|inner| inner.strip_prefix(path).ok());
        let found: BTreeSet<_> = inside
            .filter_map(|inner| Some(path.join(inner.iter().next()?)))
            .collect();
        Ok(found.into_iter().collect())
    }

    /// Writes the file, or a part of it when the disk is full. Its folder has to exist, and the file may not.
    fn WriteProgram(&self, path: &Path, program: &[u8]) -> Result<(), Box<dyn Error>> {
        if self.Holds(path) || !path.parent().is_some_and(|folder| self.Holds(folder)) {
            return Err(format!("{} cannot be a new file", path.display()).into());
        }

        let length = if self._isFull { 1 } else { program.len() };
        let written = program.iter().copied().take(length).collect();
        self._files.borrow_mut().insert(path.to_path_buf(), written);

        if self._isFull {
            return Err(format!("no space is left for {}", path.display()).into());
        }

        Ok(())
    }

    /// Renames the file as planned.
    fn Rename(&self, path: &Path, target: &Path) -> Result<(), Box<dyn Error>> {
        let mut files = self._files.borrow_mut();

        if let Some(other) = &self._otherProgram {
            files.insert(target.to_path_buf(), other.clone());
        }

        let program = files.get(path).filter(|_| !self._refusesRename).cloned();
        let program = program.ok_or_else(|| format!("no file gets the path {}", target.display()))?;
        files.remove(path);
        files.insert(target.to_path_buf(), program);
        Ok(())
    }
}