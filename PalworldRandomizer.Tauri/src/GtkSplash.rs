//! The splash on Linux.

use std::cell::Cell;
use std::error::Error;
use std::rc::Rc;

use gtk::gdk_pixbuf::{Colorspace, Pixbuf};
use gtk::glib::{Bytes, Propagation};
use gtk::prelude::*;
use tauri::Window;
use tauri::image::Image;

use crate::ISplash::ISplash;

/// The bits of each of the four values of a pixel: its red, its green, its blue and its opacity.
const _bitsPerValue: i32 = 8;

/// The bytes of a pixel.
const _bytesPerPixel: i32 = 4;

/// The splash as a picture of GTK, which draws the windows of Tauri on Linux.
pub(crate) struct GtkSplash;

impl ISplash for GtkSplash {
    /// Puts the picture under the web views of the window. Returns once GTK drew it, because the web view, which opens
    /// next, keeps GTK from drawing for a moment.
    fn Show(&self, window: &Window, picture: &Image<'_>) -> Result<(), Box<dyn Error>> {
        let mut children = window.default_vbox()?.children().into_iter();
        let found = children.find_map(|child| child.downcast::<gtk::Fixed>().ok());
        let container = found.ok_or("The window holds no container for its web views.")?;
        let (width, height) = (i32::try_from(picture.width())?, i32::try_from(picture.height())?);
        let pixels = Pixbuf::from_bytes(
            &Bytes::from(picture.rgba()),
            Colorspace::Rgb,
            true,
            _bitsPerValue,
            width,
            height,
            _bytesPerPixel * width,
        );
        let image = gtk::Image::from_pixbuf(Some(&pixels));
        let isDrawn = Rc::new(Cell::new(false));
        let drawn = Rc::clone(&isDrawn);
        image.connect_draw(move |_, _| {
            drawn.set(true);
            Propagation::Proceed
        });
        let size = window.inner_size()?.to_logical::<i32>(window.scale_factor()?);
        container.put(&image, (size.width - width) / 2, (size.height - height) / 2);
        image.show();

        while !isDrawn.get() {
            gtk::main_iteration();
        }

        image.display().flush();
        Ok(())
    }
}