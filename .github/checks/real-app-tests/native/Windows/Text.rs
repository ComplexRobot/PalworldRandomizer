//! The texts that Windows writes into memory of this program.

/// The text of the first letters.
pub(super) fn TextIn(letters: &[u16], length: usize) -> String {
    String::from_utf16_lossy(letters.get(..length).unwrap_or(letters))
}

/// The text up to the first zero.
pub(super) fn TextToZero(letters: &[u16]) -> String {
    String::from_utf16_lossy(letters.split(|&letter| letter == 0).next().unwrap_or(letters))
}