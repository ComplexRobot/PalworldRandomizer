//! What the driver asks of a probe.

use serde::Deserialize;

/// The kind of an order for a probe, with its letter. Each needs what its line says, if anything.
#[derive(Clone, Copy, Deserialize)]
pub(crate) enum ProbeOrder {
    /// Runs the script in the world of the probe. The line has the length of the script in bytes, which follows it.
    #[serde(rename = "E")]
    Evaluate,
    /// Runs the script in the world of the app. The script comes as that of `Evaluate` does.
    #[serde(rename = "A")]
    EvaluateInApp,
    /// Sends the steps of input.
    #[serde(rename = "I")]
    SendInput,
    /// Waits until the main thread of the app handled all input before it, and a window that the pointer could have
    /// moved rests. Fails when that takes too long. The page can hear of the input later.
    ///
    /// On Linux the app may still have to take the last move of the pointer, because GTK can hold that back until the
    /// next frame of the window. There the order also fails when the probe cannot see the windows.
    ///
    /// On macOS, nothing tells during the drag of a file or a text when the app heard of the last move. The order then
    /// waits until the window server has it, and then gives the app the time in which a window comes to rest.
    ///
    /// On macOS, a file dialog lies in a process of its own. While one has the keyboard, the order fails when the last
    /// input went to the dialog, as each key does. The chosen file in the state then tells that a key arrived. The
    /// order passes when the app itself took the last input, such as a move over its window.
    #[serde(rename = "S")]
    Settle,
    /// Selects the file of the path in the open dialog.
    #[cfg(target_os = "linux")]
    #[serde(rename = "C")]
    SelectFile,
    /// Has the open dialog show the files of the type with the name.
    #[cfg(target_os = "linux")]
    #[serde(rename = "T")]
    ChooseType,
    /// Clicks the button with the label in the open message.
    #[cfg(target_os = "linux")]
    #[serde(rename = "B")]
    ClickButton,
    /// Minimizes the window.
    #[cfg(target_os = "linux")]
    #[serde(rename = "M")]
    Minimize,
    /// Brings the minimized window back.
    #[cfg(target_os = "linux")]
    #[serde(rename = "R")]
    Restore,
    /// Brings the app to the front.
    #[cfg(target_os = "macos")]
    #[serde(rename = "F")]
    BringToFront,
    /// Gives the kind of the control at the point of the screen.
    #[cfg(target_os = "macos")]
    #[serde(rename = "H")]
    TellKind,
    /// Gives the number of the process that runs the page.
    #[cfg(target_os = "macos")]
    #[serde(rename = "W")]
    TellPageProcess,
}