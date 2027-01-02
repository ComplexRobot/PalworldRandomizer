//! The processes of any program.

use crate::Windows::Text::{TextIn, TextToZero};
use std::fs::File;
use std::os::windows::io::{AsRawHandle as _, FromRawHandle as _, OwnedHandle};
use windows::Win32::Foundation::{
    ERROR_ACCESS_DENIED, ERROR_INVALID_PARAMETER, ERROR_NO_MORE_FILES, FILETIME, HANDLE, NTSTATUS,
    STATUS_ACCESS_DENIED, STATUS_PARTIAL_COPY, STATUS_PROCESS_IS_TERMINATING, UNICODE_STRING,
};
use windows::Win32::System::Diagnostics::Debug::{
    MiniDumpNormal, MiniDumpWithPrivateReadWriteMemory, MiniDumpWithThreadInfo, MiniDumpWriteDump,
};
use windows::Win32::System::Diagnostics::ToolHelp::{
    CreateToolhelp32Snapshot, PROCESSENTRY32W, Process32FirstW, Process32NextW, TH32CS_SNAPPROCESS,
};
use windows::Win32::System::Threading::{
    GetProcessTimes, OpenProcess, PROCESS_ACCESS_RIGHTS, PROCESS_NAME_WIN32, PROCESS_QUERY_INFORMATION,
    PROCESS_QUERY_LIMITED_INFORMATION, PROCESS_SET_INFORMATION, PROCESS_SUSPEND_RESUME, PROCESS_TERMINATE,
    PROCESS_VM_READ, QueryFullProcessImageNameW, TerminateProcess,
};
use windows::core::{HRESULT, PWSTR, Result, link};

/// The program of WebView2.
pub const WebView: &str = "msedgewebview2.exe";

/// The failures of a question to a process that ended, that ends now, or that belongs to the system.
const _outOfReach: [HRESULT; 5] = [
    ERROR_INVALID_PARAMETER.to_hresult(),
    ERROR_ACCESS_DENIED.to_hresult(),
    STATUS_ACCESS_DENIED.to_hresult(),
    STATUS_PROCESS_IS_TERMINATING.to_hresult(),
    STATUS_PARTIAL_COPY.to_hresult(),
];

/// The most letters of the path of a program that count.
const _pathLimit: usize = 1024;

/// The number of the question for the command line.
const _commandLine: i32 = 60;

/// The number of the setting for what a process does at a fault of its own.
const _errorMode: i32 = 12;

/// The value of that setting in a program that another one than Node.js starts.
const _usualErrorMode: u32 = 1;

/// The most parts of eight bytes that a command line takes.
const _commandLineLimit: usize = 8192;

// Functions of ntdll.dll. The crate of Windows has only the first, in a part that nothing else here needs.
link!("ntdll.dll" "system" fn NtQueryInformationProcess(
    process: HANDLE,
    kind: i32,
    data: *mut u64,
    size: u32,
    used: *mut u32
) -> NTSTATUS);
link!("ntdll.dll" "system" fn NtSetInformationProcess(
    process: HANDLE,
    kind: i32,
    data: *const u32,
    size: u32
) -> NTSTATUS);
link!("ntdll.dll" "system" fn NtSuspendProcess(process: HANDLE) -> NTSTATUS);
link!("ntdll.dll" "system" fn NtResumeProcess(process: HANDLE) -> NTSTATUS);

/// An open process. Windows gives its number to no other process meanwhile.
pub(super) struct Process {
    /// What Windows calls it by.
    _handle: OwnedHandle,
}

impl Process {
    /// Asks the process of the number. Gives none for one that ended, that ends now, or that belongs to the system.
    pub(super) fn Ask<Value>(number: u32, ask: impl FnOnce(&Self) -> Result<Value>) -> Result<Option<Value>> {
        InReach(Self::Open(number).and_then(|process| ask(&process)))
    }

    /// The command line of the process of the number, which is empty for one that `Ask` gives none for.
    pub(super) fn CommandLineOf(number: u32) -> Result<String> {
        Ok(Self::Ask(number, Self::CommandLine)?.unwrap_or_default())
    }

    /// The path of the program of the process of the number.
    pub(super) fn ProgramOf(number: u32) -> Result<String> {
        Self::Open(number)?.ProgramPath()
    }

    /// Opens the process of the number to look at it.
    pub(super) fn Open(number: u32) -> Result<Self> {
        Self::OpenFor(number, PROCESS_QUERY_LIMITED_INFORMATION)
    }

    /// Stops the process of the number, or lets it go on.
    pub(super) fn Hold(number: u32, isHeld: bool) -> Result<()> {
        let process = Self::OpenFor(number, PROCESS_SUSPEND_RESUME)?;

        // SAFETY: The process is open for this.
        let status = unsafe {
            if isHeld {
                NtSuspendProcess(process.Handle())
            } else {
                NtResumeProcess(process.Handle())
            }
        };

        status.ok()
    }

    /// Ends the process of the number. Does nothing to one that `Ask` gives none for.
    pub(super) fn End(number: u32) -> Result<()> {
        InReach(Self::OpenFor(number, PROCESS_TERMINATE).and_then(|process| {
            // SAFETY: The process is open for this.
            unsafe { TerminateProcess(process.Handle(), 1) }
        }))?;
        Ok(())
    }

    /// Writes a dump of the process of the number into the file, with the memory that is its own when hasMemory is set.
    /// The process runs on.
    pub(super) fn Dump(number: u32, file: &File, hasMemory: bool) -> Result<()> {
        let process = Self::OpenFor(number, PROCESS_QUERY_INFORMATION | PROCESS_VM_READ)?;
        let target = HANDLE(file.as_raw_handle());
        let memory = if hasMemory {
            MiniDumpWithPrivateReadWriteMemory
        } else {
            MiniDumpNormal
        };
        let content = MiniDumpWithThreadInfo | memory;

        // SAFETY: The process and the file stay open until the function returns.
        unsafe { MiniDumpWriteDump(process.Handle(), number, target, content, None, None, None) }
    }

    /// Has Windows write a dump when the process of the number crashes, and each process that it starts from then on.
    /// Node.js switches that off for itself, and its programs take the setting over.
    pub(super) fn ReportCrashes(number: u32) -> Result<()> {
        let process = Self::OpenFor(number, PROCESS_SET_INFORMATION)?;
        let size = size_of::<u32>() as u32;

        // SAFETY: The function reads the four bytes of the mode.
        unsafe { NtSetInformationProcess(process.Handle(), _errorMode, &_usualErrorMode, size).ok() }
    }

    /// The time at which the process started.
    pub(super) fn StartTime(&self) -> Result<u64> {
        let mut start = FILETIME::default();
        let mut other = FILETIME::default();
        let rest = &raw mut other;

        // SAFETY: The function writes into the variables alone.
        unsafe {
            GetProcessTimes(self.Handle(), &raw mut start, rest, rest, rest)?;
        }

        Ok(u64::from(start.dwHighDateTime) << 32 | u64::from(start.dwLowDateTime))
    }

    /// The path of the program.
    fn ProgramPath(&self) -> Result<String> {
        let mut path = vec![0; _pathLimit];
        let mut length = _pathLimit as u32;
        let start = PWSTR(path.as_mut_ptr());

        // SAFETY: The function writes no more letters than the length says.
        unsafe {
            QueryFullProcessImageNameW(self.Handle(), PROCESS_NAME_WIN32, start, &raw mut length)?;
        }

        Ok(TextIn(&path, length as usize))
    }

    /// The command line.
    fn CommandLine(&self) -> Result<String> {
        let mut data = vec![0_u64; _commandLineLimit];
        let size = (_commandLineLimit * size_of::<u64>()) as u32;
        let mut used = 0;

        // SAFETY: The function writes no more bytes than the size says. They start with a string of Windows, whose
        // letters follow it in the same memory.
        unsafe {
            NtQueryInformationProcess(self.Handle(), _commandLine, data.as_mut_ptr(), size, &raw mut used).ok()?;
            let line = &*data.as_ptr().cast::<UNICODE_STRING>();
            let letters = std::slice::from_raw_parts(line.Buffer.0, usize::from(line.Length) / size_of::<u16>());
            Ok(String::from_utf16_lossy(letters))
        }
    }

    /// Opens the process of the number for the purpose.
    fn OpenFor(number: u32, purpose: PROCESS_ACCESS_RIGHTS) -> Result<Self> {
        // SAFETY: The handle is a new one, which nothing else closes.
        let handle = unsafe { OwnedHandle::from_raw_handle(OpenProcess(purpose, false, number)?.0) };
        Ok(Self { _handle: handle })
    }

    /// The process as the functions of Windows take it.
    fn Handle(&self) -> HANDLE {
        HANDLE(self._handle.as_raw_handle())
    }
}

/// The answer of a process, or none for one that ended, that ends now, or that belongs to the system.
fn InReach<Value>(answer: Result<Value>) -> Result<Option<Value>> {
    match answer {
        Err(failure) if _outOfReach.contains(&failure.code()) => Ok(None),
        answer => answer.map(Some),
    }
}

/// The processes of the machine now.
pub(super) fn AllProcesses() -> Result<Vec<PROCESSENTRY32W>> {
    let mut entry = PROCESSENTRY32W {
        dwSize: size_of::<PROCESSENTRY32W>() as u32,
        ..PROCESSENTRY32W::default()
    };
    let mut entries = Vec::new();

    // SAFETY: The handle is a new one, which nothing else closes, and the functions write into the variable alone.
    let end = unsafe {
        let list = OwnedHandle::from_raw_handle(CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)?.0);
        let processes = HANDLE(list.as_raw_handle());
        let mut found = Process32FirstW(processes, &raw mut entry);

        while found.is_ok() {
            entries.push(entry);
            found = Process32NextW(processes, &raw mut entry);
        }

        found
    };

    match end {
        Err(failure) if failure.code() != ERROR_NO_MORE_FILES.to_hresult() => Err(failure),
        _ => Ok(entries),
    }
}

/// Whether the process of the entry runs the program of the name.
pub(super) fn IsOfProgram(entry: &PROCESSENTRY32W, name: &str) -> bool {
    TextToZero(&entry.szExeFile) == name
}