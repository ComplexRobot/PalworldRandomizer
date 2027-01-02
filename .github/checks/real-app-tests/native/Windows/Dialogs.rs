//! The dialogs for a file and the messages of the app.

use crate::Dialog::{Dialog, NoButton, NoFileDialog, NoType};
use crate::Windows::Text::TextIn;
use crate::Windows::Window::{Ask, ChildOf, Halves, InputStateOf, IsInFront, IsShown, KindOf, TextOf, WindowsIn};
use std::error::Error;
use windows::Win32::Foundation::{ERROR_TIMEOUT, HWND, LPARAM, WPARAM};
use windows::Win32::System::Com::{CLSCTX_INPROC_SERVER, COINIT_MULTITHREADED, CoCreateInstance, CoInitializeEx};
use windows::Win32::UI::Accessibility::{CUIAutomation, IUIAutomation, TreeScope_Descendants};
use windows::Win32::UI::WindowsAndMessaging::{
    BN_CLICKED, CB_GETCOUNT, CB_GETCURSEL, CB_GETLBTEXT, CB_GETLBTEXTLEN, CB_SETCURSEL, CBN_SELCHANGE, GA_ROOT,
    GetAncestor, GetDlgCtrlID, GetDlgItem, GetParent, PostMessageW, WM_COMMAND, WM_SETTEXT,
};
use windows::core::{Error as WindowsError, HSTRING, Result};

/// The number of the box for the name in the dialog for a file.
const _nameBox: i32 = 0x47C;

/// The number of the list of the types in that dialog.
const _typeList: i32 = 0x470;

/// What stands before the folder in the bar of the dialog.
const _folderStart: &str = "Address: ";

/// The kind of a button.
const _buttonKind: &str = "Button";

/// The kind of a list that opens.
const _listKind: &str = "ComboBox";

/// The kind of a box that takes a text.
const _boxKind: &str = "Edit";

/// The kind of a text.
const _textKind: &str = "Static";

/// The kind of a bar, one of which tells the folder.
const _barKind: &str = "ToolbarWindow32";

/// The most milliseconds of the wait for a list.
const _listWait: u32 = 200;

/// The most milliseconds of the wait for a box that takes a path.
const _boxWait: u32 = 1000;

/// What the dialog for a file or the message shows. Gives an error when a part of it does not answer.
pub(super) fn Describe(dialog: HWND) -> Result<Dialog> {
    let title = TextOf(dialog)?;

    if let Some(name) = NameBox(dialog) {
        let mut folders = PartsOf(dialog, _barKind)
            .map(|bar| TextOf(bar).map(|text| text.strip_prefix(_folderStart).map(str::to_owned)));
        return Ok(Dialog {
            Title: title,
            HasKeys: HasKeys(name),
            Types: TypesIn(dialog)?,
            Folder: folders.find_map(Result::transpose).transpose()?,
            File: Some(TextOf(name)?).filter(|file| !file.is_empty()),
            ..Dialog::default()
        });
    }

    let parts = WindowsIn(dialog)
        .into_iter()
        .filter(|&part| IsShown(part))
        .map(|part| Ok((KindOf(part), TextOf(part)?)));
    let parts = parts.collect::<Result<Vec<_>>>()?;
    let textsOf = |own: &'static str| {
        parts
            .iter()
            .filter(move |(kind, text)| kind == own && !text.is_empty())
            .map(|(_, text)| text.clone())
    };
    Ok(Dialog {
        Title: title,
        Text: textsOf(_textKind).collect(),
        Buttons: textsOf(_buttonKind).collect(),
        HasKeys: IsInFront(dialog),
        ..Dialog::default()
    })
}

/// What `Describe` tells of the dialog. For one that does not answer, the text says that and why, and nothing else is
/// known.
pub(super) fn DescribeAny(dialog: HWND) -> Dialog {
    Describe(dialog).unwrap_or_else(|failure| Dialog {
        Text: format!("The dialog does not answer: {failure}"),
        ..Dialog::default()
    })
}

/// Puts the path into the box for the name.
pub(super) fn SelectFile(dialog: HWND, path: &str) -> std::result::Result<(), Box<dyn Error>> {
    let path = HSTRING::from(path);
    let name = NameBox(dialog).ok_or(NoFileDialog)?;
    Ask(name, WM_SETTEXT, 0, path.as_ptr() as isize, _boxWait).ok_or("The dialog does not take the path.")?;
    Ok(())
}

/// Chooses the type of files with the name, as a click in the list does.
pub(super) fn ChooseType(dialog: HWND, name: &str) -> std::result::Result<(), Box<dyn Error>> {
    let list = TypeList(dialog).ok_or(NoFileDialog)?;
    let mut places = (0..AskList(list, CB_GETCOUNT, 0, 0)?)
        .map(|place| TypeAt(list, place).map(|own| (own.as_deref() == Some(name)).then_some(place)));
    let place = places.find_map(Result::transpose).transpose()?.ok_or(NoType)?;
    AskList(list, CB_SETCURSEL, place, 0)?;
    Ok(TellParent(list, CBN_SELCHANGE)?)
}

/// Clicks the button with the label, which is the text of the button with the ampersand that can mark a letter. The
/// message gets what a clicked button sends, because BM_CLICK does nothing while it is not in front.
pub(super) fn ClickButton(dialog: HWND, label: &str) -> std::result::Result<(), Box<dyn Error>> {
    let mut buttons =
        PartsOf(dialog, _buttonKind).map(|button| TextOf(button).map(|text| (text == label).then_some(button)));
    let button = buttons.find_map(Result::transpose).transpose()?.ok_or(NoButton)?;
    Ok(TellParent(button, BN_CLICKED)?)
}

/// The texts of the message, each with a line break after it. One with a heading tells them only to what asks as a
/// screen reader does. Gives an error for a part that is gone.
pub(super) fn MessageText(dialog: HWND) -> Result<String> {
    // SAFETY: This thread uses the interface in no other way, and each object lives as long as its variable.
    unsafe {
        CoInitializeEx(None, COINIT_MULTITHREADED).ok()?;
        let reader: IUIAutomation = CoCreateInstance(&CUIAutomation, None, CLSCTX_INPROC_SERVER)?;
        let everything = reader.CreateTrueCondition()?;
        let parts = reader
            .ElementFromHandle(dialog)?
            .FindAll(TreeScope_Descendants, &everything)?;
        let names = (0..parts.Length()?).map(|place| parts.GetElement(place)?.CurrentName());
        let names = names.collect::<Result<Vec<_>>>()?;
        Ok(names
            .iter()
            .filter(|name| !name.is_empty())
            .map(|name| format!("{name}\n"))
            .collect())
    }
}

/// The parts of the dialog of the kind.
fn PartsOf(dialog: HWND, kind: &str) -> impl Iterator<Item = HWND> {
    WindowsIn(dialog).into_iter().filter(move |&part| KindOf(part) == kind)
}

/// The box for the name in the dialog for a file, or none in a message.
fn NameBox(dialog: HWND) -> Option<HWND> {
    let name = ItemOf(dialog, _nameBox)?;
    Some(
        ChildOf(name, _listKind)
            .and_then(|list| ChildOf(list, _boxKind))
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
    // SAFETY: The function only looks up a window.
    let top = unsafe { GetAncestor(window, GA_ROOT) };
    IsInFront(top) && InputStateOf(window).is_some_and(|state| state.hwndFocus == window)
}

/// The list of the types in the dialog, or none before the dialog has it.
fn TypeList(dialog: HWND) -> Option<HWND> {
    ItemOf(dialog, _typeList).or_else(|| ChildOf(dialog, _listKind))
}

/// The names of the types of files that the dialog offers, the chosen one first.
fn TypesIn(dialog: HWND) -> Result<Vec<String>> {
    let Some(list) = TypeList(dialog) else {
        return Ok(Vec::new());
    };
    let count = AskList(list, CB_GETCOUNT, 0, 0)?;
    // The list gives a number that no place has when nothing is chosen.
    let chosen = Some(AskList(list, CB_GETCURSEL, 0, 0)?).filter(|&place| place < count);
    let others = (0..count).filter(|&place| Some(place) != chosen);
    chosen
        .into_iter()
        .chain(others)
        .filter_map(|place| TypeAt(list, place).transpose())
        .collect()
}

/// The name of the type at the place in the list, or none when the list has no text there.
fn TypeAt(list: HWND, place: usize) -> Result<Option<String>> {
    let length = AskList(list, CB_GETLBTEXTLEN, place, 0)?;
    // The list gives a length that no text has for a place without one.
    let Some(size) = u16::try_from(length).ok().and_then(|length| length.checked_add(1)) else {
        return Ok(None);
    };
    let mut name = vec![0_u16; size.into()];
    let length = AskList(list, CB_GETLBTEXT, place, name.as_mut_ptr() as isize)?;
    Ok(Some(TextIn(&name, length)))
}

/// The answer of the list of the types to the message. Gives an error when the list does not answer in time.
fn AskList(list: HWND, message: u32, word: usize, data: isize) -> Result<usize> {
    let answer = Ask(list, message, word, data, _listWait);
    answer.ok_or_else(|| WindowsError::new(ERROR_TIMEOUT.to_hresult(), "The list of the types does not answer."))
}

/// Tells the window around the part what happened to the part.
fn TellParent(part: HWND, event: u32) -> Result<()> {
    // SAFETY: The message takes the number of the part with the event, and the part.
    unsafe {
        let word = WPARAM(Halves(GetDlgCtrlID(part) as u32, event) as usize);
        PostMessageW(Some(GetParent(part)?), WM_COMMAND, word, LPARAM(part.0 as isize))
    }
}