//! What the driver asks of the program beside the app.

use serde::Deserialize;

/// The kind of an order, with its letter. Each needs what its line says, if anything.
#[derive(Clone, Copy, Deserialize)]
pub(super) enum HelperOrder {
    /// Tells of the windows of the process from now on.
    #[serde(rename = "W")]
    Watch,
    /// Sends the steps of input.
    #[serde(rename = "I")]
    SendInput,
    /// Waits until the threads of the app and its web view handled all input before it. Fails when that takes too long.
    /// The page can hear of the input later.
    #[serde(rename = "S")]
    Settle,
    /// Puts the path into the open dialog for a file.
    #[serde(rename = "C")]
    SelectFile,
    /// Has the open dialog show the files of the type with the name.
    #[serde(rename = "T")]
    ChooseType,
    /// Gives what the open message says, or nothing while none is open.
    #[serde(rename = "Q")]
    ReadMessage,
    /// Clicks the button with the label in the open message.
    #[serde(rename = "B")]
    ClickButton,
    /// Minimizes the window.
    #[serde(rename = "M")]
    Minimize,
    /// Brings the minimized window back.
    #[serde(rename = "R")]
    Restore,
    /// Brings the window to the front.
    #[serde(rename = "F")]
    BringToFront,
    /// Gives the processes that the app started.
    #[serde(rename = "P")]
    ListProcesses,
    /// Tells whether the app crashes now, with 1 or 0.
    #[serde(rename = "J")]
    TellCrash,
    /// Ends the app with the processes that it started.
    #[serde(rename = "K")]
    EndProcesses,
    /// Stops the process.
    #[serde(rename = "Z")]
    StopProcess,
    /// Lets the stopped process go on.
    #[serde(rename = "Y")]
    ContinueProcess,
    /// Opens the first file that the pattern finds once that exists, so that no program can rename or remove the file,
    /// and gives its name.
    #[serde(rename = "O")]
    HoldFile,
    /// Closes that file.
    #[serde(rename = "X")]
    ReleaseFile,
    /// Turns the contrast theme of Windows on for 1, and off for 0.
    #[serde(rename = "V")]
    SetContrast,
    /// Sets the scale of the display, in steps from the one that Windows recommends, and gives the step before.
    #[serde(rename = "G")]
    SetScale,
    /// Gives a line for each of the points of the screen: the part of the window there and what `Describe` tells of
    /// that window.
    #[serde(rename = "H")]
    TellParts,
    /// Gives the kind of the window at the point of the screen.
    #[serde(rename = "N")]
    TellKind,
    /// Gives a line for each window that shows above that of the app.
    #[serde(rename = "U")]
    ListAbove,
    /// Shows the window of the drags with the offer of `DragOffer`, or hides it for the size 0.
    #[serde(rename = "D")]
    ShowSource,
}