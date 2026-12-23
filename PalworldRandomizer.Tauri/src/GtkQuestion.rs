//! The messages on Linux.

use std::error::Error;
use std::sync::mpsc::channel;

use gtk::glib::idle_add_once;
use gtk::prelude::*;
use gtk::{ButtonsType, DialogFlags, MessageDialog, MessageType, ResponseType, Window};
use tauri_plugin_log::log::error;

use crate::IQuestion::{_title, IQuestion};

/// The messages of GTK, which draws the windows of Tauri on Linux.
pub(crate) struct GtkQuestion;

impl IQuestion for GtkQuestion {
    /// Has the main thread show the message, because GTK runs on that thread alone.
    fn Ask(&self, text: &str, yes: &str, no: &str) -> Result<bool, Box<dyn Error>> {
        let (sender, choice) = channel();
        let (text, yes, no) = (text.to_owned(), yes.to_owned(), no.to_owned());
        idle_add_once(move || {
            let noFlags = DialogFlags::empty();
            let dialog = MessageDialog::new(None::<&Window>, noFlags, MessageType::Error, ButtonsType::None, &text);
            dialog.set_title(_title);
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