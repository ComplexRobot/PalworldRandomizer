//! The program beside the app. It also has a window from which the driver drags. The driver reaches the page by itself,
//! over the protocol of the browser.

use crate::Answer::{Answer, Nothing};
use crate::Clock::LookPause;
use crate::DragOffer::DragOffer;
use crate::Driver::Driver;
use crate::InputStep::InputStep;
use crate::Order::Order;
use crate::Point::ReadPoint;
use crate::Windows::AppWindows::AppWindows;
use crate::Windows::DragSource::DragSource;
use crate::Windows::HelperOrder::HelperOrder;
use crate::Windows::Process::Process;
use crate::Windows::Relative::{FamilyOf, Relative};
use crate::Windows::Window::{Ask, Describe, Halves, KindOf, WindowAt};
use crate::Windows::{Crash, HeldFile, Input, Machine};
use std::error::Error;
use std::fs::File;
use std::io::{Stdout, stdin, stdout};
use std::sync::Arc;
use std::thread;
use windows::Win32::UI::WindowsAndMessaging::WM_NCHITTEST;

/// The most milliseconds of the wait for a window that tells its part at a point.
const _partWait: u32 = 1000;

/// The app of the helper.
struct App {
    /// Its number.
    pub Number: u32,
    /// Its process, which stays open, so that no other one gets the number.
    pub Process: Process,
    /// Its windows.
    pub Windows: Arc<AppWindows>,
}

impl App {
    /// The app and the processes that it started.
    fn Family(&self) -> windows::core::Result<Vec<Relative>> {
        FamilyOf(self.Number, &self.Process)
    }

    /// Ends the app and the processes that it started. Prints each failure, because the driver does not wait for the
    /// answer.
    fn End(&self) -> windows::core::Result<()> {
        let family = self.Family().inspect_err(|failure| {
            eprintln!("The helper ends no process of the app, because it cannot list them: {failure}");
        })?;
        family.iter().for_each(|relative| {
            if let Err(failure) = Process::End(relative.Number) {
                eprintln!("The process {} of the app goes on: {failure}", relative.Number);
            }
        });
        Ok(())
    }
}

/// What the helper has at hand.
struct Helper {
    /// The connection to the driver.
    _driver: Arc<Driver<Stdout>>,
    /// The app, once the driver named it.
    _app: Option<App>,
    /// The window of the drags, once the driver asked for it.
    _source: Option<DragSource>,
    /// The file that no program can rename or remove.
    _heldFile: Option<File>,
}

/// Follows the orders of the driver until it ends.
pub fn Run() -> Result<(), Box<dyn Error>> {
    Machine::ShowWindowsInDrags()?;
    let mut helper = Helper {
        _driver: Arc::new(Driver::New(stdout())),
        _app: None,
        _source: None,
        _heldFile: None,
    };
    let mut reader = stdin().lock();

    while let Some(order) = Order::<HelperOrder>::Read(&mut reader)? {
        let answer = helper.Obey(&order);
        helper._driver.Answer(order.Number, answer);
    }

    Ok(())
}

impl Helper {
    /// Does what the order asks for.
    fn Obey(&mut self, order: &Order<HelperOrder>) -> Answer {
        let rest = order.Rest.as_str();

        match order.Kind {
            HelperOrder::Watch => self.Watch(rest.parse()?)?,
            HelperOrder::SendInput => Input::Send(&InputStep::ReadAll(rest)?)?,
            HelperOrder::ShowSource => self.ShowSource(rest)?,
            HelperOrder::HoldFile => {
                let (file, name) = HeldFile::HoldFile(rest)?;
                self._heldFile = Some(file);
                return Ok(name);
            }
            HelperOrder::ReleaseFile => self._heldFile = None,
            HelperOrder::SetContrast => Machine::SetContrast(rest == "1")?,
            HelperOrder::SetScale => return Ok(Machine::SetScaleOfDisplay(rest.parse()?)?.to_string()),
            HelperOrder::StopProcess => Process::Hold(rest.parse()?, true)?,
            HelperOrder::ContinueProcess => Process::Hold(rest.parse()?, false)?,
            HelperOrder::TellParts => return PartsAt(rest),
            HelperOrder::TellKind => return Ok(KindOf(WindowAt(ReadPoint(rest)?))),
            HelperOrder::ListProcesses => {
                let family = self.App()?.Family()?;
                return Ok(family
                    .iter()
                    .skip(1)
                    .map(Relative::Describe)
                    .collect::<Result<_, _>>()?);
            }
            HelperOrder::TellCrash => {
                let app = self.App()?;
                return Ok(u8::from(Crash::IsUnderWay(app.Number, &app.Windows)?).to_string());
            }
            HelperOrder::EndProcesses => self.App()?.End()?,
            HelperOrder::Settle => self.Windows()?.Settle()?,
            HelperOrder::SelectFile => self.Windows()?.SelectFile(rest)?,
            HelperOrder::ChooseType => self.Windows()?.ChooseType(rest)?,
            HelperOrder::ClickButton => self.Windows()?.ClickButton(rest)?,
            HelperOrder::ReadMessage => return Ok(self.Windows()?.MessageText()?),
            HelperOrder::ListAbove => return Ok(self.Windows()?.Above()?),
            HelperOrder::Minimize => self.Windows()?.Minimize()?,
            HelperOrder::Restore => self.Windows()?.Restore()?,
            HelperOrder::BringToFront => self.Windows()?.BringToFront()?,
        }

        Ok(Nothing.to_owned())
    }

    /// The app that the driver named.
    fn App(&self) -> Result<&App, Box<dyn Error>> {
        Ok(self._app.as_ref().ok_or("The driver named no app.")?)
    }

    /// The windows of that app.
    fn Windows(&self) -> Result<&AppWindows, Box<dyn Error>> {
        Ok(&self.App()?.Windows)
    }

    /// Tells the driver of the windows of the process from now on, and has Windows write a dump when it crashes.
    fn Watch(&mut self, process: u32) -> Result<(), Box<dyn Error>> {
        // The checks need no dump, and an app that has just ended takes no setting any more.
        if let Err(failure) = Process::ReportCrashes(process) {
            eprintln!("Windows will write no dump when the app crashes: {failure}");
        }

        let windows = Arc::new(AppWindows::New(process, Arc::clone(&self._driver)));
        let looking = Arc::clone(&windows);
        self._app = Some(App {
            Number: process,
            Process: Process::Open(process)?,
            Windows: windows,
        });
        thread::spawn(move || {
            loop {
                if let Err(failure) = looking.Look() {
                    eprintln!("The helper cannot look at the windows: {failure}");
                }

                thread::sleep(LookPause);
            }
        });
        Ok(())
    }

    /// Shows the window of the drags with the offer, or hides it.
    fn ShowSource(&mut self, offer: &str) -> Result<(), Box<dyn Error>> {
        let offer = DragOffer::Read(offer)?;
        let source = match self._source.take() {
            Some(source) => source,
            None => DragSource::Start(Arc::clone(&self._driver))?,
        };
        self._source.insert(source).Show(offer)
    }
}

/// The windows at the points, each on a line: the part there, by the code that the window gives to Windows, and what
/// the window is.
fn PartsAt(points: &str) -> Answer {
    points
        .split_whitespace()
        .map(|text| {
            let (left, top) = ReadPoint::<i32>(text)?;
            let place = Halves(left as u32, top as u32);
            let window = WindowAt((left, top));
            let part = Ask(window, WM_NCHITTEST, 0, place as isize, _partWait);
            let part = part.ok_or_else(|| format!("The window at {text} tells nothing: {}", Describe(window)))? as i32;
            Ok(format!("{part}\t{}\n", Describe(window)))
        })
        .collect()
}