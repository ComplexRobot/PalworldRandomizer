//! The messages on Linux.

use crate::INotice::INotice;
use crate::IQuestion::{_title, IQuestion};
use gtk::glib::idle_add_once;
use gtk::prelude::*;
use gtk::{ButtonsType, DialogFlags, MessageDialog, MessageType, ResponseType, Window};
use std::error::Error;
use std::sync::mpsc::channel;
use tauri_plugin_log::log::error;

/// The messages of GTK, which draws the windows of Tauri on Linux.
pub(crate) struct GtkQuestion;

/// The message with the text and the buttons, which does not show yet.
fn NewMessage(text: &str, buttons: ButtonsType) -> MessageDialog {
    let noFlags = DialogFlags::empty();
    let dialog = MessageDialog::new(None::<&Window>, noFlags, MessageType::Error, buttons, text);
    dialog.set_title(_title);
    dialog
}

impl IQuestion for GtkQuestion {
    /// Has the main thread show the message, because GTK runs on that thread alone.
    fn Ask(&self, text: &str, yes: &str, no: &str) -> Result<bool, Box<dyn Error>> {
        let (sender, choice) = channel();
        let (text, yes, no) = (text.to_owned(), yes.to_owned(), no.to_owned());
        idle_add_once(move || {
            let dialog = NewMessage(&text, ButtonsType::None);
            dialog.add_button(&yes, ResponseType::Yes);
            dialog.add_button(&no, ResponseType::No);
            dialog.set_default_response(ResponseType::Yes);
            dialog.connect_response(move |dialog, response| {
                dialog.hide();

                if let Err(failure) = sender.send(response == ResponseType::Yes) {
                    error!("{failure}");
                }
            });
            dialog.show_all();
        });
        Ok(choice.recv()?)
    }
}

impl INotice for GtkQuestion {
    /// Shows the message in a loop of GTK, which returns once the user closed it.
    fn Tell(&self, text: &str) {
        NewMessage(text, ButtonsType::Ok).run();
    }
}