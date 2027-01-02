//! The processes that the app started, and those that they started.

use crate::Windows::Process::{AllProcesses, IsOfProgram, Process, WebView};
use crate::Windows::Text::TextToZero;
use windows::Win32::System::Diagnostics::ToolHelp::PROCESSENTRY32W;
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
    /// The name of its program, which is empty for the app itself.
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
        Ok(Process::CommandLineOf(self.Number)?.contains(&format!("{_appStart}{app}{_appEnd}")))
    }

    /// The process as the driver reads it: its number, its name, and what it does for WebView2, such as "renderer". The
    /// one of WebView2 without that is the browser itself.
    pub(super) fn Describe(&self) -> Result<String> {
        let line = Process::CommandLineOf(self.Number)?;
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
    let browsers = entries.iter().filter(|entry| IsOfProgram(entry, WebView));
    let browsers = browsers
        .filter_map(|entry| Relative::Of(entry).transpose())
        .map(|browser| {
            let browser = browser?;
            Ok(browser.IsBrowserOf(number)?.then_some(browser))
        });
    family.extend(browsers.filter_map(Result::transpose).collect::<Result<Vec<_>>>()?);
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