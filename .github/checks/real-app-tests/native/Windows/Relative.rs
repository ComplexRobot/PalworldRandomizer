//! The processes that the app started, and those that they started.

use crate::Windows::Process::{Process, WebView};
use crate::Windows::Text::TextToZero;
use std::os::windows::io::{AsRawHandle as _, FromRawHandle as _, OwnedHandle};
use windows::Win32::Foundation::HANDLE;
use windows::Win32::System::Diagnostics::ToolHelp::{
    CreateToolhelp32Snapshot, PROCESSENTRY32W, Process32FirstW, Process32NextW, TH32CS_SNAPPROCESS,
};
use windows::core::Result;

/// What stands before the kind of a process of WebView2 in its command line.
const _kindStart: &str = "--type=";

/// What stands before the number of its app in the command line of the browser of WebView2.
const _appStart: &str = "--mojo-named-platform-channel-pipe=";

/// What stands after that number.
const _appEnd: &str = ".";

/// A process of the app.
pub(super) struct Relative {
    /// Its number.
    pub Number: u32,
    /// The name of its program.
    pub Name: String,
    /// The time at which it started.
    pub StartTime: u64,
}

impl Relative {
    /// The process of the entry, or none when it ended meanwhile or belongs to the system.
    fn Of(entry: &PROCESSENTRY32W) -> Result<Option<Self>> {
        let start = Process::Ask(entry.th32ProcessID, Process::StartTime)?;
        Ok(start.map(|start| Self {
            Number: entry.th32ProcessID,
            Name: TextToZero(&entry.szExeFile),
            StartTime: start,
        }))
    }

    /// Whether the process of WebView2 is the browser of the app with the number. Windows at times has its Explorer
    /// start that one in place of an app with the rights of an administrator.
    fn IsBrowserOf(&self, app: u32) -> Result<bool> {
        Ok(self.CommandLine()?.contains(&format!("{_appStart}{app}{_appEnd}")))
    }

    /// The command line, which is empty when the process ended.
    fn CommandLine(&self) -> Result<String> {
        Ok(Process::Ask(self.Number, Process::CommandLine)?.unwrap_or_default())
    }

    /// The process as the driver reads it: its number, its name, and what it does for WebView2, such as "renderer". The
    /// one of WebView2 without that is the browser itself.
    pub(super) fn Describe(&self) -> Result<String> {
        let line = self.CommandLine()?;
        let kind = line.split_once(_kindStart).and_then(|(_, rest)| rest.split(' ').next());
        let kind = kind.map(|kind| format!(" {kind}")).unwrap_or_default();
        Ok(format!("{} {}{kind};", self.Number, self.Name))
    }
}

/// The app, which comes first, its browser and the processes that descend from them.
pub(super) fn FamilyOf(number: u32, app: &Process) -> Result<Vec<Relative>> {
    let entries = AllProcesses()?;
    let mut family = vec![Relative {
        Number: number,
        Name: String::new(),
        StartTime: app.StartTime()?,
    }];
    let browsers = entries.iter().filter(|entry| TextToZero(&entry.szExeFile) == WebView);

    for browser in browsers.filter_map(|entry| Relative::Of(entry).transpose()) {
        let browser = browser?;

        if browser.IsBrowserOf(number)? {
            family.push(browser);
        }
    }

    let mut parent = 0;

    while let Some(own) = family.get(parent) {
        let (number, startTime) = (own.Number, own.StartTime);
        let children = entries.iter().filter(|entry| entry.th32ParentProcessID == number);
        let children = children.filter_map(|entry| Relative::Of(entry).transpose());
        let children = children.collect::<Result<Vec<_>>>()?.into_iter();
        // Windows soon gives the number of an ended parent to another process, which then starts after the child.
        let children = children.filter(|child| child.StartTime >= startTime);
        let known: Vec<_> = family.iter().map(|relative| relative.Number).collect();
        family.extend(children.filter(|child| !known.contains(&child.Number)));
        parent += 1;
    }

    Ok(family)
}

/// The processes of the machine now.
pub(super) fn AllProcesses() -> Result<Vec<PROCESSENTRY32W>> {
    let mut entry = PROCESSENTRY32W {
        dwSize: size_of::<PROCESSENTRY32W>() as u32,
        ..PROCESSENTRY32W::default()
    };
    let mut entries = Vec::new();

    // SAFETY: The handle is a new one, which nothing else closes, and the functions write into the variable alone.
    unsafe {
        let list = OwnedHandle::from_raw_handle(CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)?.0);
        let processes = HANDLE(list.as_raw_handle());
        let mut found = Process32FirstW(processes, &raw mut entry);

        while found.is_ok() {
            entries.push(entry);
            found = Process32NextW(processes, &raw mut entry);
        }
    }

    Ok(entries)
}