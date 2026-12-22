//! The splash, a picture that the host draws into the window itself before the web view opens over it.
use std::{error::Error, sync::mpsc::Sender};
use tauri::{Window, image::Image};

/// The icon and the name of the app on the color that the page has at first.
static PICTURE: Image<'static> = tauri::include_image!("Pictures/splash.png");

/// The color of the picture's edge.
pub const BACKGROUND: tauri::window::Color = tauri::window::Color(18, 18, 18, 255);

/// Puts the picture in the middle of the container that holds the web view. Sends drawn each time GTK draws it.
#[cfg(target_os = "linux")]
pub fn draw(window: &Window, drawn: Sender<()>) -> Result<(), Box<dyn Error>> {
    use gtk::{gdk_pixbuf::*, prelude::*};
    let (width, height) = (PICTURE.width() as i32, PICTURE.height() as i32);
    let pixels = gtk::glib::Bytes::from_static(PICTURE.rgba());
    let picture = Pixbuf::from_bytes(&pixels, Colorspace::Rgb, true, 8, width, height, 4 * width);
    let image = gtk::Image::from_pixbuf(Some(&picture));
    let size = window.inner_size()?.to_logical::<i32>(window.scale_factor()?);
    let container = window.default_vbox()?.children().pop().and_then(|child| child.downcast::<gtk::Fixed>().ok());
    container.ok_or("The window holds no container.")?.put(
        &image,
        (size.width - width) / 2,
        (size.height - height) / 2,
    );
    image.connect_draw(move |_, _| {
        _ = drawn.send(());
        gtk::glib::Propagation::Proceed
    });
    image.show();
    Ok(())
}

/// Fills the window with the color of the picture's edge, copies the picture into its middle and sends drawn.
#[cfg(not(target_os = "linux"))]
pub fn draw(window: &Window, drawn: Sender<()>) -> Result<(), Box<dyn Error>> {
    let size = window.inner_size()?;
    let scale = window.scale_factor()?.round().max(1.0) as usize;
    let (width, height) = (size.width as usize, size.height as usize);
    let (picture_width, picture_height) = (PICTURE.width() as usize, PICTURE.height() as usize);
    let color = |x: usize, y: usize| {
        let start = 4 * (y * picture_width + x);
        let pixel = &PICTURE.rgba()[start..start + 3];
        u32::from_be_bytes([0, pixel[0], pixel[1], pixel[2]])
    };
    let context = softbuffer::Context::new(window.clone())?;
    let mut surface = softbuffer::Surface::new(&context, window.clone())?;
    surface.resize(size.width.try_into()?, size.height.try_into()?)?;
    let mut pixels = surface.buffer_mut()?;
    pixels.fill(color(0, 0));
    let left = width.saturating_sub(picture_width * scale) / 2;
    let top = height.saturating_sub(picture_height * scale) / 2;
    for y in 0..(picture_height * scale).min(height) {
        for x in 0..(picture_width * scale).min(width) {
            pixels[(top + y) * width + left + x] = color(x / scale, y / scale);
        }
    }
    pixels.present()?;
    // The window shows the surface as long as it exists.
    std::mem::forget(surface);
    drawn.send(())?;
    Ok(())
}
