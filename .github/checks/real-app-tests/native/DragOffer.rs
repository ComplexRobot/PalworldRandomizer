//! What the driver drags from the window of another program.

/// The place of the window and what a drag from it holds.
#[derive(Clone, Default)]
pub(crate) struct DragOffer {
    /// The distance of the window from the left side of the screen.
    pub Left: i32,
    /// The distance from the top of the screen.
    pub Top: i32,
    /// The width and the height of the window.
    pub Size: i32,
    /// Whether the value is a text. It tells of a file otherwise.
    pub IsText: bool,
    /// The text, or the path or address of the file.
    pub Value: String,
}

impl DragOffer {
    /// Reads the numbers, the kind of the value and the value, with a space between them. Gives none for another text.
    pub(crate) fn Read(text: &str) -> Option<Self> {
        let mut parts = text.splitn(5, ' ');
        Some(Self {
            Left: parts.next()?.parse().ok()?,
            Top: parts.next()?.parse().ok()?,
            Size: parts.next()?.parse().ok()?,
            IsText: parts.next()? == "text",
            Value: parts.next()?.to_owned(),
        })
    }
}