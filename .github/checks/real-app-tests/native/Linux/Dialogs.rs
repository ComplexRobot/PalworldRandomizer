//! The windows of the app beside its own: dialogs, messages, lists and menus.

use crate::Dialog::Dialog;
use gtk::prelude::*;
use gtk::{Button, Container, FileChooser, MessageDialog, ResponseType, Widget, Window, WindowType};

/// The open windows of the app.
fn OpenWindows() -> impl Iterator<Item = Window> {
    let windows = Window::list_toplevels()
        .into_iter()
        .filter_map(|widget| widget.downcast().ok());
    windows.filter(Window::is_mapped)
}

/// The number of the open lists and menus, which have no frame, and the dialogs beside the window of the app.
pub(super) fn Describe(top: Option<&Widget>) -> (usize, Vec<Dialog>) {
    let others = OpenWindows().filter(|window| Some(window.upcast_ref()) != top);
    let (popUps, dialogs): (Vec<_>, Vec<_>) = others.partition(|window| window.window_type() == WindowType::Popup);
    (popUps.len(), dialogs.iter().map(DescribeOne).collect())
}

/// The open dialog that chooses a file.
pub(super) fn OpenChooser() -> Option<FileChooser> {
    OpenWindows().find_map(|window| window.dynamic_cast().ok())
}

/// The button with the label in the open message.
pub(super) fn MessageButton(label: &str) -> Option<Button> {
    let message = OpenWindows().find(ObjectExt::is::<MessageDialog>)?;
    ButtonsIn(message.upcast_ref())
        .into_iter()
        .find(|button| button.label().as_deref() == Some(label))
}

/// The names of the types of files that the dialog offers, the chosen one first.
fn TypesOf(chooser: &FileChooser) -> Vec<String> {
    let chosen = chooser.filter();
    let others = chooser
        .list_filters()
        .into_iter()
        .filter(|filter| Some(filter) != chosen.as_ref());
    let names = chosen
        .clone()
        .into_iter()
        .chain(others)
        .filter_map(|filter| filter.name());
    names.map(Into::into).collect()
}

/// What the dialog or the message shows.
fn DescribeOne(window: &Window) -> Dialog {
    let common = Dialog {
        Title: window.title().unwrap_or_default().into(),
        HasKeys: window.is_active(),
        ..Dialog::default()
    };

    if let Some(chooser) = window.dynamic_cast_ref::<FileChooser>() {
        let accept = window
            .downcast_ref::<gtk::Dialog>()
            .and_then(|dialog| dialog.widget_for_response(ResponseType::Accept));
        let file = chooser
            .filename()
            .filter(|_| accept.is_some_and(|button| button.is_sensitive()));
        return Dialog {
            Types: TypesOf(chooser),
            Folder: chooser.current_folder().map(|path| path.to_string_lossy().into_owned()),
            File: file.map(|path| path.to_string_lossy().into_owned()),
            ..common
        };
    }

    let message = window.downcast_ref::<MessageDialog>();
    let text = message.and_then(|message| message.property::<Option<String>>("text"));
    let labels = ButtonsIn(window.upcast_ref())
        .into_iter()
        .filter_map(|button| button.label());
    Dialog {
        Text: text.unwrap_or_default(),
        Buttons: labels.map(Into::into).collect(),
        ..common
    }
}

/// The buttons within the widget that show.
fn ButtonsIn(widget: &Widget) -> Vec<Button> {
    if let Some(button) = widget.downcast_ref::<Button>() {
        return button.is_mapped().then(|| button.clone()).into_iter().collect();
    }

    let mut buttons = Vec::new();

    if let Some(container) = widget.downcast_ref::<Container>() {
        container.forall(|part| buttons.extend(ButtonsIn(part)));
    }

    buttons
}