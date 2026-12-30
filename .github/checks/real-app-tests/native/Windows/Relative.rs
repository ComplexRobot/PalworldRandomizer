//! The processes that the app started, and those that they started.

use crate::Windows::Process::Process;
use crate::Windows::Window::TextIn;
use std::os::windows::io::{AsRawHandle as _, FromRawHandle as _, OwnedHandle};
use windows::Win32::Foundation::HANDLE;
use windows::Win32::System::Diagnostics::ToolHelp::{
    CreateToolhelp32Snapshot, PROCESSENTRY32W, Process32FirstW, Process32NextW, TH32CS_SNAPPROCESS,
};
use windows::core::Result;

/// What stands before the kind of a process of WebView2 in its command line.
const _kindStart: &str = "--type=";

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
    /// The process as the driver reads it: its number, its name, and what it does for WebView2, such as "renderer". The
    /// one of WebView2 without that is the browser itself.
    pub(super) fn Describe(&self) -> String {
        let line = Process::Open(self.Number)
            .and_then(|process| process.CommandLine())
            .unwrap_or_default();
        let kind = line.split_once(_kindStart).and_then(|(_, rest)| rest.split(' ').next());
        let kind = kind.map(|kind| format!(" {kind}")).unwrap_or_default();
        format!("{} {}{kind};", self.Number, self.Name)
    }
}

/// The app, which comes first, and the processes that descend from it.
pub(super) fn FamilyOf(number: u32, app: &Process) -> Result<Vec<Relative>> {
    let entries = AllProcesses()?;
    let mut family = vec![Relative {
        Number: number,
        Name: String::new(),
        StartTime: app.StartTime()?,
    }];
    let mut parent = 0;

    while let Some(own) = family.get(parent) {
        let (number, startTime) = (own.Number, own.StartTime);
        // Windows soon gives the number of an ended parent to another process, which then starts after the child.
        let children = entries.iter().filter(|entry| entry.th32ParentProcessID == number);
        let children = children.filter_map(|entry| {
            let start = Process::Open(entry.th32ProcessID)
                .and_then(|process| process.StartTime())
                .ok()?;
            let length = entry.szExeFile.iter().position(|&letter| letter == 0)?;
            (start >= startTime).then(|| Relative {
                Number: entry.th32ProcessID,
                Name: TextIn(&entry.szExeFile, length),
                StartTime: start,
            })
        });
        let known: Vec<_> = family.iter().map(|relative| relative.Number).collect();
        family.extend(children.filter(|child| !known.contains(&child.Number)));
        parent += 1;
    }

    Ok(family)
}

/// The processes of the machine now.
fn AllProcesses() -> Result<Vec<PROCESSENTRY32W>> {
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