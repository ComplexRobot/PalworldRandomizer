//! What the driver drags from the window of another program.

use std::error::Error;

/// The place of the window and what a drag from it holds.
#[derive(Clone, Default)]
pub(crate) struct DragOffer {
    /// The distance of the window from the left side of the screen.
    pub Left: i32,
    /// The distance from the top of the screen.
    pub Top: i32,
    /// The width and the height of the window.
    pub Size: i32,
    /// Whether the value is a text. Otherwise it names a file, or on macOS also a page of the web.
    pub IsText: bool,
    /// The text, the path of the file, or the address of the file or the page.
    pub Value: String,
}

impl DragOffer {
    /// Reads the numbers, the kind of the value and the value, with a space between them.
    pub(crate) fn Read(text: &str) -> Result<Self, Box<dyn Error>> {
        let parts = text.splitn(5, ' ').collect::<Vec<_>>();
        let &[left, top, size, kind, value] = parts.as_slice() else {
            return Err(format!("An offer has three numbers, a kind and a value, and not \"{text}\".").into());
        };
        Ok(Self {
            Left: left.parse()?,
            Top: top.parse()?,
            Size: size.parse()?,
            IsText: match kind {
                "text" => true,
                "address" | "file" => false,
                _ => return Err(format!("Nothing of the kind \"{kind}\" can be dragged.").into()),
            },
            Value: value.to_owned(),
        })
    }

    /// Reads an order for the window: "show" with an offer, or "hide", which gives none.
    #[cfg(unix)]
    pub(crate) fn ReadOrder(line: &str) -> Result<Option<Self>, Box<dyn Error>> {
        match line.split_once(' ') {
            None if line == "hide" => Ok(None),
            Some(("show", offer)) => Self::Read(offer).map(Some),
            _ => Err(format!("The window of the drags does not know the order \"{line}\".").into()),
        }
    }
}