//! The splash on Windows and macOS.

use std::error::Error;

#[cfg(target_os = "macos")]
use objc2_quartz_core::CATransaction;
use softbuffer::{Context, Surface};
use tauri::Window;
use tauri::image::Image;

use crate::ISplash::ISplash;

/// The bytes of a pixel of the picture: its red, its green, its blue and its opacity.
const _bytesPerPixel: usize = 4;

/// The splash as pixels of the window itself.
pub(crate) struct SurfaceSplash;

/// The color of the pixel of the picture, in the form that a surface takes.
fn ColorAt(picture: &Image<'_>, column: usize, row: usize) -> u32 {
    let start = _bytesPerPixel * (row * picture.width() as usize + column);
    let pixel = &picture.rgba()[start..start + _bytesPerPixel];
    u32::from_be_bytes([0, pixel[0], pixel[1], pixel[2]])
}

impl ISplash for SurfaceSplash {
    /// Fills the window with the color of the corner of the picture and copies the picture into its middle, each pixel
    /// as often as the scale of the screen asks for.
    fn Show(&self, window: &Window, picture: &Image<'_>) -> Result<(), Box<dyn Error>> {
        let size = window.inner_size()?;
        let scale = window.scale_factor()?.round().max(1.0) as usize;
        let (width, height) = (size.width as usize, size.height as usize);
        let shownWidth = scale * picture.width() as usize;
        let shownHeight = scale * picture.height() as usize;
        let left = width.saturating_sub(shownWidth) / 2;
        let top = height.saturating_sub(shownHeight) / 2;
        let context = Context::new(window.clone())?;
        let mut surface = Surface::new(&context, window.clone())?;
        surface.resize(size.width.try_into()?, size.height.try_into()?)?;
        let mut pixels = surface.buffer_mut()?;
        pixels.fill(ColorAt(picture, 0, 0));

        for y in 0..shownHeight.min(height) {
            for x in 0..shownWidth.min(width) {
                pixels[(top + y) * width + left + x] = ColorAt(picture, x / scale, y / scale);
            }
        }

        pixels.present()?;
        // macOS puts new pixels on the screen only once the event loop goes on, which is after the web view opened.
        #[cfg(target_os = "macos")]
        CATransaction::flush();
        Ok(())
    }
}