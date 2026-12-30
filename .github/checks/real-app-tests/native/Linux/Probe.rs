//! The probe in the app on Linux. It takes these orders:
//! - E and A with a length and a script on the next lines run the script in the world of the probe, or in that of the
//!   app.
//! - I sends the steps of input.
//! - S answers once the window manager and the app came to rest.
//! - C with a path selects the file in the open dialog, and T with a name has it show the files of the type.
//! - B with a label clicks the button of the open message.
//! - M minimizes the window, and R brings it back.

use crate::Driver::{Driver, Nothing};
use crate::InputStep::InputStep;
use crate::LastTold::LastTold;
use crate::Linux::AppWindow::AppWindow;
use crate::Linux::Dialogs;
use crate::Linux::Input::Input;
use crate::Order::Order;
use crate::WindowState::WindowState;
use gdkx11::X11Window;
use gtk::gio::Cancellable;
use gtk::glib::thread_guard::ThreadGuard;
use gtk::glib::{ControlFlow, idle_add_once, timeout_add_local};
use gtk::prelude::*;
use std::cell::RefCell;
use std::env::var_os;
use std::error::Error;
use std::ffi::OsStr;
use std::fs::read_to_string;
use std::io::BufReader;
use std::os::unix::net::UnixStream;
use std::sync::Arc;
use std::thread;
use std::time::Duration;
use webkit2gtk::{
    UserContentInjectedFrames, UserContentManagerExt as _, UserScript, UserScriptInjectionTime, WebView,
    WebViewExt as _,
};
use x11rb::errors::ReplyError;

/// The script world that the probe and the driver share, which the app cannot see.
const _world: &str = "probe";

/// The time between two looks at the windows. No single event tells of each change.
const _lookPause: Duration = Duration::from_millis(4);

/// What the probe knows of the app. Only the main thread uses it, on which alone GTK and WebKitGTK run.
pub(super) struct Probe {
    /// The connection to the driver.
    _driver: Arc<Driver<UnixStream>>,
    /// The web view with the page of the app, once it exists.
    _view: RefCell<Option<WebView>>,
    /// What the X server says of the window.
    _window: AppWindow,
    /// The state that the driver knows.
    _told: RefCell<LastTold<WindowState>>,
}

impl Probe {
    /// Connects to the driver at the socket, and follows its orders and the windows from then on.
    pub(super) fn Start(socket: &OsStr) -> Result<Arc<ThreadGuard<Self>>, Box<dyn Error>> {
        let stream = UnixStream::connect(socket)?;
        let probe = Arc::new(ThreadGuard::new(Self {
            _driver: Arc::new(Driver::New(stream.try_clone()?)),
            _view: RefCell::new(None),
            _window: AppWindow::Open()?,
            _told: RefCell::new(LastTold::New("State")),
        }));
        let (looking, listening) = (Arc::clone(&probe), Arc::clone(&probe));
        let driver = Arc::clone(&probe.get_ref()._driver);
        timeout_add_local(_lookPause, move || {
            looking.get_ref().Look();
            ControlFlow::Continue
        });
        thread::spawn(move || {
            if let Err(failure) = Listen(stream, &driver, &listening) {
                eprintln!("The probe stopped: {failure}");
            }
        });
        Ok(probe)
    }

    /// Adds the script of the driver to the first web view of the app, before that gets its first address.
    pub(super) fn Attach(&self, view: WebView) -> Result<(), Box<dyn Error>> {
        if self._view.borrow().is_some() {
            return Ok(());
        }

        let script = read_to_string(var_os("PROBE_SCRIPT").ok_or("The driver named no script.")?)?;
        let manager = view.user_content_manager().ok_or("The web view takes no script.")?;
        let (frames, time) = (UserContentInjectedFrames::TopFrame, UserScriptInjectionTime::Start);
        manager.add_script(&UserScript::for_world(&script, frames, time, _world, &[], &[]));
        self._view.replace(Some(view));
        Ok(())
    }

    /// Tells the driver the state of the windows when it differs from the one told last. A window can end between two
    /// questions to the X server, and the next look then finds that.
    fn Look(&self) {
        match self.State() {
            Ok(state) => self._told.borrow_mut().Tell(&self._driver, state),
            Err(ReplyError::X11Error(_)) => (),
            Err(failure) => eprintln!("The probe cannot see the window: {failure}"),
        }
    }

    /// The state of the windows now. An app that could not start has only a message.
    fn State(&self) -> Result<WindowState, ReplyError> {
        let view = self._view.borrow();
        let top = view.as_ref().and_then(WidgetExt::toplevel);
        let window = top
            .as_ref()
            .and_then(WidgetExt::window)
            .and_then(|window| window.downcast::<X11Window>().ok());
        let title = top
            .as_ref()
            .and_then(|top| top.downcast_ref::<gtk::Window>())
            .and_then(GtkWindowExt::title);
        let (popUps, dialogs) = Dialogs::Describe(top.as_ref());
        // The numbers of the X server have 32 bits, and those of its library in C have 64.
        let state = window
            .map(|window| self._window.State(window.xid() as u32))
            .transpose()?;
        Ok(WindowState {
            Title: title.unwrap_or_default().into(),
            IsPageInPlace: view.as_ref().zip(top.as_ref()).is_some_and(|(view, top)| {
                view.translate_coordinates(top, 0, 0) == Some((0_i32, 0_i32))
                    && view.allocated_width() == top.allocated_width()
                    && view.allocated_height() == top.allocated_height()
            }),
            PopUpCount: popUps,
            Dialogs: dialogs,
            ..state.unwrap_or_default()
        })
    }

    /// Does what the order asks for, and answers. The answer to a click goes first, because the click can end the app.
    fn Obey(&self, order: &Order) {
        let button = Dialogs::MessageButton(&order.Rest);
        let done = match order.Letter {
            'E' => return self.Evaluate(order, Some(_world)),
            'A' => return self.Evaluate(order, None),
            'S' => {
                self.Look();
                Ok(())
            }
            'C' => SelectFile(&order.Rest),
            'T' => ChooseType(&order.Rest),
            'B' => button
                .as_ref()
                .map(|_| ())
                .ok_or_else(|| "No message with this button is open.".into()),
            'M' => self.Window().map(|window| window.iconify()),
            'R' => self.Window().map(|window| {
                window.deiconify();
                window.present();
            }),
            _ => Err("The probe does not know this order.".into()),
        };
        self._driver.Answer(order.Number, done.map(|()| Nothing.to_owned()));

        if let Some(button) = button.filter(|_| order.Letter == 'B') {
            button.emit_clicked();
        }
    }

    /// The window of the app.
    fn Window(&self) -> Result<gtk::Window, Box<dyn Error>> {
        let top = self._view.borrow().as_ref().and_then(WidgetExt::toplevel);
        top.and_then(|top| top.downcast().ok())
            .ok_or_else(|| "The app opened no window.".into())
    }

    /// Runs the script of the order in the world of the page, and answers with what it gives.
    fn Evaluate(&self, order: &Order, world: Option<&str>) {
        let (driver, number) = (Arc::clone(&self._driver), order.Number);

        if let Some(view) = &*self._view.borrow() {
            view.call_async_javascript_function(&order.Rest, None, world, None, Cancellable::NONE, move |answer| {
                driver.Answer(number, answer.map(|value| value.to_string()));
            });
        } else {
            driver.Answer(number, Err("The app opened no page."));
        }
    }
}

/// Takes the orders of the driver until it ends. The input goes out from here, so that the app handles one event while
/// the next one comes, and all other orders go to the main thread.
fn Listen(
    stream: UnixStream,
    driver: &Driver<UnixStream>,
    probe: &Arc<ThreadGuard<Probe>>,
) -> Result<(), Box<dyn Error>> {
    let mut input = Input::Open(var_os("PROBE_POINTER").is_some_and(|pointer| pointer == "mutter"))?;
    let mut reader = BufReader::new(stream);

    while let Some(mut order) = Order::Read(&mut reader)? {
        match order.Letter {
            'I' => {
                let sent = InputStep::ReadAll(&order.Rest)
                    .map_err(Into::into)
                    .and_then(|steps| input.Send(&steps));
                driver.Answer(order.Number, sent.map(|()| Nothing.to_owned()));
                continue;
            }
            'E' | 'A' => order.Rest = order.ReadScript(&mut reader)?,
            'S' => input.MeetManager()?,
            _ => (),
        }

        let probe = Arc::clone(probe);
        idle_add_once(move || probe.get_ref().Obey(&order));
    }

    Ok(())
}

/// Selects the file in the open dialog.
fn SelectFile(path: &str) -> Result<(), Box<dyn Error>> {
    let chooser = Dialogs::OpenChooser().ok_or("No dialog for a file is open.")?;
    chooser.set_filename(path);
    Ok(())
}

/// Has the open dialog show the files of the type with the name.
fn ChooseType(name: &str) -> Result<(), Box<dyn Error>> {
    let chooser = Dialogs::OpenChooser();
    let filters = chooser.iter().flat_map(FileChooserExt::list_filters);
    let found = filters
        .into_iter()
        .find(|filter| filter.name().as_deref() == Some(name));
    let (chooser, filter) = chooser
        .as_ref()
        .zip(found)
        .ok_or("No open dialog offers this type of files.")?;
    chooser.set_filter(&filter);
    Ok(())
}