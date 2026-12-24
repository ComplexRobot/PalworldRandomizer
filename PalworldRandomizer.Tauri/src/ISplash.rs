//! What the window shows before its page can.

use std::error::Error;
use tauri::Window;
use tauri::image::Image;

/// The bytes of a pixel of the picture: its red, its green, its blue and its opacity.
pub(crate) const _bytesPerPixel: u8 = 4;

/// The splash of the app.
pub(crate) trait ISplash {
    /// Shows the picture in the middle of the window, which the page covers later.
    fn Show(&self, window: &Window, picture: &Image<'_>) -> Result<(), Box<dyn Error>>;
}