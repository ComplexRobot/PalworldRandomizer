//! The app's .NET process, with one JSON frame a line on its standard input and output.
use serde::{Deserialize, Serialize};
use std::{
    env::consts::EXE_SUFFIX,
    io::{self, BufRead, BufReader, Write},
    path::PathBuf,
    process::{Child, ChildStdin, Command, Stdio},
    sync::{Mutex, mpsc::Sender},
};

/// One line of the standard input or output: the kind of the frame and the text it carries.
#[derive(Serialize, Deserialize)]
#[serde(rename_all = "PascalCase")]
pub struct Frame {
    pub kind: String,
    pub text: String,
}

/// The running process. It ends by itself once its standard input closes, also when this process dies.
pub struct AppProcess {
    child: Mutex<Child>,
    input: Mutex<Option<ChildStdin>>,
    ready: Mutex<Option<Sender<()>>>,
}

impl AppProcess {
    /// Starts the process. Returns it with its frames, which end when it ends. Drops ready once the page is ready.
    pub fn start(ready: Sender<()>) -> io::Result<(Self, impl Iterator<Item = Frame> + Send)> {
        let mut child = Command::new(path()?).stdin(Stdio::piped()).stdout(Stdio::piped()).spawn()?;
        let input = Mutex::new(child.stdin.take());
        let output = BufReader::new(child.stdout.take().ok_or(io::ErrorKind::BrokenPipe)?);
        let frames = output.lines().map_while(Result::ok).map(|line| {
            serde_json::from_str(&line).unwrap_or_else(|error| panic!("{error} in the line {line}"))
        });
        Ok((Self { child: Mutex::new(child), input, ready: Mutex::new(Some(ready)) }, frames))
    }

    /// Lets the app's updates go to the page.
    pub fn page_is_ready(&self) {
        self.ready.lock().unwrap().take();
    }

    /// Hands the app a frame. Does nothing once the process is gone, whose end the reader of its frames reports.
    pub fn send(&self, kind: &str, text: &str) {
        let frame = Frame { kind: kind.into(), text: text.into() };
        if let Some(input) = self.input.lock().unwrap().as_mut() {
            _ = writeln!(input, "{}", serde_json::to_string(&frame).unwrap());
        }
    }

    /// Whether the host closes the process itself.
    pub fn is_closing(&self) -> bool {
        self.input.lock().unwrap().is_none()
    }

    /// Closes the standard input of the process and waits until it ended.
    pub fn close(&self) {
        self.input.lock().unwrap().take();
        if !crate::fault("app-process-stays") {
            _ = self.child.lock().unwrap().wait();
        }
    }
}

/// The executable of the app's .NET process beside this one.
#[cfg(not(feature = "one-file"))]
fn path() -> io::Result<PathBuf> {
    Ok(std::env::current_exe()?.with_file_name(format!("PalworldRandomizer.AppProcess{EXE_SUFFIX}")))
}

/// The executable of the app's .NET process, unpacked from this one at the first start of each version.
#[cfg(feature = "one-file")]
fn path() -> io::Result<PathBuf> {
    let name = concat!("PalworldRandomizer.AppProcess-", env!("APP_KEY"));
    let path = std::env::temp_dir().join(format!("{name}{EXE_SUFFIX}"));
    if !path.exists() {
        let unfinished = path.with_extension("unfinished");
        std::fs::write(&unfinished, include_bytes!(env!("APP_PROCESS")))?;
        #[cfg(unix)]
        std::fs::set_permissions(&unfinished, std::os::unix::fs::PermissionsExt::from_mode(0o700))?;
        std::fs::rename(&unfinished, &path)?;
        crate::end_phase("Unpacked");
    }
    Ok(path)
}
