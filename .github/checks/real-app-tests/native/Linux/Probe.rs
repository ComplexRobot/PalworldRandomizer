//! The probe in the app on Linux.

use crate::Answer::{Answer, Nothing};
use crate::Clock::LookPause;
use crate::Dialog::{NoButton, NoFileDialog, NoType};
use crate::Driver::Driver;
use crate::InputStep::InputStep;
use crate::LastTold::LastTold;
use crate::Linux::AppWindow::AppWindow;
use crate::Linux::Dialogs;
use crate::Linux::Input::Input;
use crate::Order::Order;
use crate::ProbeOrder::ProbeOrder;
use crate::Probing::{Listen, ReadScript, World};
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
use std::os::unix::net::UnixStream;
use std::sync::Arc;
use std::sync::atomic::AtomicBool;
use webkit2gtk::{
    UserContentInjectedFrames, UserContentManagerExt as _, UserScript, UserScriptInjectionTime, WebView,
    WebViewExt as _,
};
use x11rb::errors::ReplyError;

/// The variable that names what moves the pointer.
const _pointerVariable: &str = "PROBE_POINTER";

/// The value of that variable when Mutter does. XTEST does otherwise.
const _mutter: &str = "mutter";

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
        let isButtonDown = Arc::new(AtomicBool::new(false));
        let probe = Arc::new(ThreadGuard::new(Self {
            _driver: Arc::new(Driver::New(stream.try_clone()?)),
            _view: RefCell::new(None),
            _window: AppWindow::Open(Arc::clone(&isButtonDown))?,
            _told: RefCell::new(LastTold::New("State")),
        }));
        let (looking, listening) = (Arc::clone(&probe), Arc::clone(&probe));
        let driver = Arc::clone(&probe.get_ref()._driver);
        timeout_add_local(LookPause, move || {
            match looking.get_ref().Look() {
                // A window can end between two questions to the X server, and the next look then finds that.
                Ok(()) | Err(ReplyError::X11Error(_)) => (),
                Err(failure) => eprintln!("{}", NoSight(&failure)),
            }

            ControlFlow::Continue
        });
        let isUnderMutter = var_os(_pointerVariable).is_some_and(|pointer| pointer == _mutter);
        Listen(
            stream,
            driver,
            move || Input::Open(isUnderMutter, isButtonDown),
            ObeyBeside,
            move |order| {
                let probe = Arc::clone(&listening);
                idle_add_once(move || probe.get_ref().Obey(&order));
            },
        );
        Ok(probe)
    }

    /// Adds the script of the driver to the first web view of the app, before that gets its first address.
    pub(super) fn Attach(&self, view: WebView) -> Result<(), Box<dyn Error>> {
        if self._view.borrow().is_some() {
            return Ok(());
        }

        let script = ReadScript()?;
        let manager = view.user_content_manager().ok_or("The web view takes no script.")?;
        let (frames, time) = (UserContentInjectedFrames::TopFrame, UserScriptInjectionTime::Start);
        manager.add_script(&UserScript::for_world(&script, frames, time, World, &[], &[]));
        self._view.replace(Some(view));
        Ok(())
    }

    /// Tells the driver the state of the windows when it differs from the one told last. Gives an error when the X
    /// server does not tell the state.
    fn Look(&self) -> Result<(), ReplyError> {
        let state = self.State()?;
        self._told.borrow_mut().Tell(&self._driver, state);
        Ok(())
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

    /// Does what the order asks for, and answers.
    fn Obey(&self, order: &Order<ProbeOrder>) {
        let done = match order.Kind {
            ProbeOrder::Evaluate => return self.Evaluate(order, Some(World)),
            ProbeOrder::EvaluateInApp => return self.Evaluate(order, None),
            ProbeOrder::Settle => self.Look().map_err(|failure| NoSight(&failure).into()),
            ProbeOrder::SelectFile => SelectFile(&order.Rest),
            ProbeOrder::ChooseType => ChooseType(&order.Rest),
            ProbeOrder::ClickButton => return self.ClickButton(order),
            ProbeOrder::Minimize => self.Window().map(|window| window.iconify()),
            ProbeOrder::Restore => self.Window().map(|window| {
                window.deiconify();
                window.present();
            }),
            // The thread that reads the orders does this one.
            ProbeOrder::SendInput => return,
        };
        self._driver.Answer(order.Number, done.map(|()| Nothing.to_owned()));
    }

    /// Clicks the button with the label of the order in the open message. The answer goes first, because the click can
    /// end the app.
    fn ClickButton(&self, order: &Order<ProbeOrder>) {
        let Some(button) = Dialogs::MessageButton(&order.Rest) else {
            return self._driver.Answer(order.Number, Err(NoButton));
        };
        self._driver.Answer::<&str>(order.Number, Ok(Nothing.to_owned()));
        button.emit_clicked();
    }

    /// The window of the app.
    fn Window(&self) -> Result<gtk::Window, Box<dyn Error>> {
        let top = self._view.borrow().as_ref().and_then(WidgetExt::toplevel);
        top.and_then(|top| top.downcast().ok())
            .ok_or_else(|| "The app opened no window.".into())
    }

    /// Runs the script of the order in the world of the page, and answers with the text that JavaScript makes
    /// of what it gives.
    fn Evaluate(&self, order: &Order<ProbeOrder>, world: Option<&str>) {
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

/// Says that the X server does not tell the state of the windows, and why.
fn NoSight(failure: &ReplyError) -> String {
    format!("The probe cannot see the window: {failure}")
}

/// Does an order that needs no main thread. `Settle` goes on to that thread once the window manager is done.
fn ObeyBeside(input: &mut Input, order: &Order<ProbeOrder>) -> Option<Answer> {
    let done = match order.Kind {
        ProbeOrder::SendInput => InputStep::ReadAll(&order.Rest).and_then(|steps| input.Send(&steps)),
        ProbeOrder::Settle => return input.Settle().err().map(Err),
        ProbeOrder::Evaluate
        | ProbeOrder::EvaluateInApp
        | ProbeOrder::SelectFile
        | ProbeOrder::ChooseType
        | ProbeOrder::ClickButton
        | ProbeOrder::Minimize
        | ProbeOrder::Restore => return None,
    };
    Some(done.map(|()| Nothing.to_owned()))
}

/// Selects the file in the open dialog.
fn SelectFile(path: &str) -> Result<(), Box<dyn Error>> {
    let chooser = Dialogs::OpenChooser().ok_or(NoFileDialog)?;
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
    let (chooser, filter) = chooser.as_ref().zip(found).ok_or(NoType)?;
    chooser.set_filter(&filter);
    Ok(())
}