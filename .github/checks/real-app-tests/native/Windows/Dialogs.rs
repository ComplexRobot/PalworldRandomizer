//! The dialogs for a file and the messages of the app.

use crate::Dialog::Dialog;
use crate::Windows::Window::{Ask, ChildOf, KindOf, TextIn, TextOf, WindowsIn};
use windows::Win32::Foundation::{HWND, LPARAM, WPARAM};
use windows::Win32::System::Com::{CLSCTX_INPROC_SERVER, COINIT_MULTITHREADED, CoCreateInstance, CoInitializeEx};
use windows::Win32::UI::Accessibility::{CUIAutomation, IUIAutomation, TreeScope_Descendants};
use windows::Win32::UI::WindowsAndMessaging::{
    BN_CLICKED, CB_GETCOUNT, CB_GETCURSEL, CB_GETLBTEXT, CB_GETLBTEXTLEN, CB_SETCURSEL, CBN_SELCHANGE, GA_ROOT,
    GUITHREADINFO, GetAncestor, GetDlgCtrlID, GetDlgItem, GetForegroundWindow, GetGUIThreadInfo, GetParent,
    GetWindowThreadProcessId, IsWindowVisible, PostMessageW, WM_COMMAND, WM_SETTEXT,
};
use windows::core::{HSTRING, Result};

/// The number of the box for the name in the dialog for a file.
const _nameBox: i32 = 0x47C;

/// The number of the list of the types in that dialog.
const _typeList: i32 = 0x470;

/// What stands before the folder in the bar of the dialog.
const _folderStart: &str = "Address: ";

/// The most milliseconds of the wait for a list.
const _listWait: u32 = 200;

/// The most milliseconds of the wait for a box that takes a path.
const _boxWait: u32 = 1000;

/// What the dialog for a file or the message shows.
pub(super) fn Describe(dialog: HWND) -> Dialog {
    let title = TextOf(dialog);

    if let Some(name) = NameBox(dialog) {
        let mut parts = WindowsIn(dialog)
            .into_iter()
            .filter(|&part| KindOf(part) == "ToolbarWindow32");
        let folder = parts.find_map(|part| TextOf(part).strip_prefix(_folderStart).map(str::to_owned));
        return Dialog {
            Title: title,
            HasKeys: HasKeys(name),
            Types: TypesIn(dialog),
            Folder: Some(folder.unwrap_or_default()),
            File: Some(TextOf(name)).filter(|file| !file.is_empty()),
            ..Dialog::default()
        };
    }

    // SAFETY: The function only looks up whether the window shows.
    let isShown = |&part: &HWND| unsafe { IsWindowVisible(part) }.as_bool();
    let parts = WindowsIn(dialog)
        .into_iter()
        .filter(isShown)
        .map(|part| (KindOf(part), TextOf(part)));
    let parts: Vec<_> = parts.filter(|(_, text)| !text.is_empty()).collect();
    let textsOf = |own: &'static str| {
        parts
            .iter()
            .filter(move |(kind, _)| kind == own)
            .map(|(_, text)| text.clone())
    };
    Dialog {
        Title: title,
        Text: textsOf("Static").collect(),
        Buttons: textsOf("Button").collect(),
        // SAFETY: The function only looks up a window.
        HasKeys: dialog == unsafe { GetForegroundWindow() },
        ..Dialog::default()
    }
}

/// Puts the path into the box for the name. Gives none without such a box.
pub(super) fn SelectFile(dialog: HWND, path: &str) -> Option<()> {
    let path = HSTRING::from(path);
    Ask(NameBox(dialog)?, WM_SETTEXT, 0, path.as_ptr() as isize, _boxWait).map(|_| ())
}

/// Chooses the type of files with the name, as a click in the list does. Gives none when the dialog has no such type.
pub(super) fn ChooseType(dialog: HWND, name: &str) -> Option<()> {
    let list = TypeList(dialog)?;
    let count = Ask(list, CB_GETCOUNT, 0, 0, _listWait)?;
    let place = (0..count).find(|&place| TypeAt(list, place).as_deref() == Some(name))?;
    Ask(list, CB_SETCURSEL, place, 0, _listWait)?;
    TellParent(list, CBN_SELCHANGE).ok()
}

/// Clicks the button with the label, which can mark its first letter with an ampersand. Gives none without such a
/// button. The message gets what a clicked button sends, because BM_CLICK does nothing while it is not in front.
pub(super) fn ClickButton(dialog: HWND, label: &str) -> Option<()> {
    let mut parts = WindowsIn(dialog).into_iter().filter(|&part| KindOf(part) == "Button");
    let button = parts.find(|&part| {
        let text = TextOf(part);
        text.strip_prefix('&').unwrap_or(&text) == label
    })?;
    TellParent(button, BN_CLICKED).ok()
}

/// The texts of the message, each with a line break after it. One with a heading tells them only to what asks as a
/// screen reader does.
pub(super) fn MessageText(dialog: HWND) -> Result<String> {
    // SAFETY: This thread uses the interface in no other way, and each object lives as long as its variable.
    unsafe {
        CoInitializeEx(None, COINIT_MULTITHREADED).ok()?;
        let reader: IUIAutomation = CoCreateInstance(&CUIAutomation, None, CLSCTX_INPROC_SERVER)?;
        let everything = reader.CreateTrueCondition()?;
        let parts = reader
            .ElementFromHandle(dialog)?
            .FindAll(TreeScope_Descendants, &everything)?;
        let names = (0..parts.Length()?).filter_map(|place| parts.GetElement(place).ok()?.CurrentName().ok());
        Ok(names
            .filter(|name| !name.is_empty())
            .map(|name| format!("{name}\n"))
            .collect())
    }
}

/// The box for the name in the dialog for a file, or none in a message.
fn NameBox(dialog: HWND) -> Option<HWND> {
    let name = ItemOf(dialog, _nameBox)?;
    Some(
        ChildOf(name, "ComboBox")
            .and_then(|list| ChildOf(list, "Edit"))
            .unwrap_or(name),
    )
}

/// The part of the dialog with the number.
fn ItemOf(dialog: HWND, number: i32) -> Option<HWND> {
    // SAFETY: The function only looks up a window.
    unsafe { GetDlgItem(Some(dialog), number) }.ok()
}

/// Whether the window has the keys.
fn HasKeys(window: HWND) -> bool {
    let mut info = GUITHREADINFO {
        cbSize: size_of::<GUITHREADINFO>() as u32,
        ..GUITHREADINFO::default()
    };

    // SAFETY: The functions only look up windows, and write into the variable alone.
    unsafe {
        GetGUIThreadInfo(GetWindowThreadProcessId(window, None), &raw mut info).is_ok()
            && info.hwndFocus == window
            && GetForegroundWindow() == GetAncestor(window, GA_ROOT)
    }
}

/// The list of the types in the dialog, or none before the dialog has it.
fn TypeList(dialog: HWND) -> Option<HWND> {
    ItemOf(dialog, _typeList).or_else(|| ChildOf(dialog, "ComboBox"))
}

/// The names of the types of files that the dialog offers, the chosen one first.
fn TypesIn(dialog: HWND) -> Vec<String> {
    let Some(list) = TypeList(dialog) else {
        return Vec::new();
    };
    let count = Ask(list, CB_GETCOUNT, 0, 0, _listWait).unwrap_or_default();
    // The list gives a number that no place has when nothing is chosen.
    let chosen = Ask(list, CB_GETCURSEL, 0, 0, _listWait).filter(|&place| place < count);
    let others = (0..count).filter(|&place| Some(place) != chosen);
    chosen
        .into_iter()
        .chain(others)
        .filter_map(|place| TypeAt(list, place))
        .collect()
}

/// The name of the type at the place in the list.
fn TypeAt(list: HWND, place: usize) -> Option<String> {
    let length = Ask(list, CB_GETLBTEXTLEN, place, 0, _listWait)?;
    let mut name = vec![0_u16; u16::try_from(length).ok()?.checked_add(1)?.into()];
    let length = Ask(list, CB_GETLBTEXT, place, name.as_mut_ptr() as isize, _listWait)?;
    Some(TextIn(&name, length))
}

/// Tells the window around the part what happened to the part.
fn TellParent(part: HWND, event: u32) -> Result<()> {
    // SAFETY: The message takes the number of the part with the event, and the part.
    unsafe {
        let number = GetDlgCtrlID(part) as u32 & 0xFFFF;
        let word = WPARAM((event << 16 | number) as usize);
        PostMessageW(Some(GetParent(part)?), WM_COMMAND, word, LPARAM(part.0 as isize))
    }
}