//! Whom the app asks while it watches a page.

/// A side that a test can put out of reach.
#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) enum AskedSide {
    /// The user in front of the page.
    User,

    /// The page itself.
    Page,
}