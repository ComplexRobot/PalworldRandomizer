//! The title bar that macOS lays over the row of tabs.

use objc2::MainThreadMarker;
use objc2_app_kit::{
    NSAccessibility as _, NSApplication, NSAutoresizingMaskOptions, NSButton, NSView, NSWindowOrderingMode,
};
use std::error::Error;

/// Lays an invisible button behind all that the content view of a window shows. The button stays as large as the view.
fn AddButton(thread: MainThreadMarker, content: &NSView) -> Result<(), Box<dyn Error>> {
    let button = NSButton::new(thread);
    button.setTransparent(true);
    button.setRefusesFirstResponder(true);
    // A screen reader reads the cell of a button and not the button itself.
    let cell = button.cell().ok_or("The button behind the page has no cell.")?;
    cell.setAccessibilityElement(false);
    button.setFrame(content.bounds());
    button.setAutoresizingMask(
        NSAutoresizingMaskOptions::ViewWidthSizable | NSAutoresizingMaskOptions::ViewHeightSizable,
    );
    content.addSubview_positioned_relativeTo(&button, NSWindowOrderingMode::Below, None);
    Ok(())
}

/// Keeps macOS from dragging the window by the title bar, because that takes the window along with a dragged tab. The
/// page starts the drags of the window by itself. macOS leaves out each place of the title bar where the window has a
/// button, also behind another view. So an invisible button lies behind the whole page. Neither the keyboard nor a
/// screen reader reaches it, and a click does so only while the splash shows, and does nothing.
pub(crate) fn LeaveDragsToPage() -> Result<(), Box<dyn Error>> {
    let thread = MainThreadMarker::new().ok_or("Only the main thread can change the window.")?;
    let windows = NSApplication::sharedApplication(thread).windows().to_vec();
    let mut contents = windows.iter().filter_map(|window| window.contentView());
    contents.try_for_each(|content| AddButton(thread, &content))
}