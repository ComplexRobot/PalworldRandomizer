//! What the driver learns of the windows of the app on macOS.

use crate::Dialog::Dialog;
use crate::WindowState::WindowState;
use objc2::rc::Retained;
use objc2::runtime::AnyObject;
use objc2::{MainThreadMarker, MainThreadOnly as _};
use objc2_app_kit::{NSApplication, NSEvent, NSOpenPanel, NSSavePanel, NSScreen, NSWindow, NSWindowButton};
use objc2_core_foundation::CFRetained;
use objc2_core_graphics::{CGWindowListCopyWindowInfo, CGWindowListOption};
use objc2_foundation::{NSArray, NSDictionary, NSNumber, NSPoint, NSRect, NSString, NSURL, ns_string};
use objc2_web_kit::WKWebView;
use serde::Serialize;

/// The windows of the app now, with the names of IMacWindowState.ts.
#[derive(PartialEq, Serialize)]
pub(super) struct MacWindowState {
    /// What every system tells.
    #[serde(flatten)]
    pub Common: WindowState,
    /// Whether the window is in full screen, once the animation ended.
    pub IsFullScreen: bool,
    /// Whether a click in the middle of the window reaches it. A closed dialog stays on the screen for a moment.
    pub IsOnTop: bool,
    /// Whether the box for a path is open over the dialog for a file.
    pub HasPathBox: bool,
    /// The middle of the red button, or none while the window has no such button.
    pub CloseButton: Option<(f64, f64)>,
    /// The middle of the green button.
    pub ZoomButton: Option<(f64, f64)>,
}

impl MacWindowState {
    /// The state of the window of the view, or none before the window exists. The view knows neither the number of the
    /// open menus nor whether the animation of the full screen ended.
    pub(super) fn Of(view: &WKWebView, menuCount: usize, isFullScreen: bool) -> Option<Self> {
        let thread = MainThreadMarker::from(view);
        let app = NSApplication::sharedApplication(thread);
        let window = view.window()?;
        let content = window.contentView()?;
        let screenHeight = NSScreen::screens(thread).firstObject()?.frame().size.height;
        let inside = window.convertRectToScreen(content.frame());
        let corner = CornerOf(inside, screenHeight);
        let dialogs = OpenDialogs(&app);
        let middle = window.frame().mid();
        let onTop = NSWindow::windowNumberAtPoint_belowWindowWithWindowNumber(middle, 0, thread);
        Some(Self {
            IsFullScreen: isFullScreen,
            IsOnTop: onTop == window.windowNumber(),
            HasPathBox: dialogs.iter().any(|dialog| !dialog.sheets().is_empty()),
            CloseButton: MiddleOf(&window, NSWindowButton::CloseButton, screenHeight),
            ZoomButton: MiddleOf(&window, NSWindowButton::ZoomButton, screenHeight),
            Common: WindowState {
                Left: corner.x as i32,
                Top: corner.y as i32,
                Width: inside.size.width as i32,
                Height: inside.size.height as i32,
                Title: window.title().to_string(),
                IsVisible: window.isVisible(),
                IsActive: app.isActive() && window.isKeyWindow(),
                IsMaximized: window.isZoomed(),
                IsMinimized: window.isMiniaturized(),
                IsMouseHeld: NSEvent::pressedMouseButtons() != 0,
                IsDragged: None,
                IsHung: None,
                LeastSize: None,
                IsPageInPlace: view.convertRect_toView(view.bounds(), Some(&content)) == content.bounds(),
                PopUpCount: menuCount,
                Dialogs: dialogs.iter().map(|dialog| Describe(dialog)).collect(),
            },
        })
    }
}

/// The corner of the window by the window server, and by AppKit in the app, which follows later. Gives none for the
/// server when it does not know the window.
pub(super) fn PlacesOf(window: &NSWindow) -> [Option<(i32, i32)>; 2] {
    let screen = NSScreen::screens(window.mtm()).firstObject();
    let corner = screen.map(|screen| CornerOf(window.frame(), screen.frame().size.height));
    let app = corner.map(|corner| (corner.x as i32, corner.y as i32));
    [ServerPlaceOf(window), app]
}

/// Whether the window server shows the window. AppKit in the program is ahead of the server.
pub(super) fn IsOnScreen(window: &NSWindow) -> bool {
    let shown = ServerEntryOf(window).and_then(|entry| entry.objectForKey(ns_string!("kCGWindowIsOnscreen")));
    shown.is_some_and(|shown| shown.downcast::<NSNumber>().is_ok_and(|shown| shown.as_bool()))
}

/// The corner of the window by the window server.
fn ServerPlaceOf(window: &NSWindow) -> Option<(i32, i32)> {
    let place = ServerEntryOf(window)?.objectForKey(ns_string!("kCGWindowBounds"))?;
    let place = place.downcast::<NSDictionary>().ok()?;
    let read = |name: &NSString| Some(place.objectForKey(name)?.downcast::<NSNumber>().ok()?.as_f64() as i32);
    Some((read(ns_string!("X"))?, read(ns_string!("Y"))?))
}

/// What the window server knows of the window.
fn ServerEntryOf(window: &NSWindow) -> Option<Retained<NSDictionary<NSString, AnyObject>>> {
    let number = window.windowNumber().try_into().ok()?;
    let list = CGWindowListCopyWindowInfo(CGWindowListOption::OptionIncludingWindow, number)?;
    // SAFETY: An array of Core Foundation is one of Foundation too, and this one holds a dictionary for each window.
    // The new owner takes over the count of the old one.
    let list = unsafe {
        let list = CFRetained::into_raw(list).as_ptr();
        Retained::from_raw(list.cast::<NSArray<NSDictionary<NSString, AnyObject>>>())
    }?;
    list.firstObject()
}

/// The upper left corner of the frame. The driver counts from the top of the screen, and AppKit from its bottom.
fn CornerOf(frame: NSRect, screenHeight: f64) -> NSPoint {
    NSPoint::new(frame.min().x, screenHeight - frame.max().y)
}

/// The middle of the button of the system on the screen.
fn MiddleOf(window: &NSWindow, kind: NSWindowButton, screenHeight: f64) -> Option<(f64, f64)> {
    let button = window.standardWindowButton(kind)?;
    let place = button.convertRect_toView(button.bounds(), None);
    let place = button.window()?.convertRectToScreen(place);
    let corner = CornerOf(place, screenHeight);
    Some((corner.x + place.size.width / 2.0, corner.y + place.size.height / 2.0))
}

/// The open dialogs for a file.
fn OpenDialogs(app: &NSApplication) -> Vec<Retained<NSSavePanel>> {
    let windows = app.windows().to_vec().into_iter().filter(|window| window.isVisible());
    windows.filter_map(|window| window.downcast().ok()).collect()
}

/// What the dialog for a file shows. While the box for a path is open over it, the keys go to that box.
fn Describe(dialog: &NSSavePanel) -> Dialog {
    let message = dialog.message().to_string();
    let file = dialog
        .downcast_ref::<NSOpenPanel>()
        .map_or_else(|| dialog.URL(), |dialog| dialog.URLs().firstObject());
    Dialog {
        Title: if message.is_empty() {
            dialog.title().to_string()
        } else {
            message
        },
        HasKeys: dialog.isKeyWindow() || !dialog.sheets().is_empty(),
        Folder: dialog.directoryURL().and_then(|folder| PathOf(&folder)),
        File: file.and_then(|file| PathOf(&file)),
        ..Dialog::default()
    }
}

/// The path of the file.
fn PathOf(address: &NSURL) -> Option<String> {
    address.path().map(|path| path.to_string())
}