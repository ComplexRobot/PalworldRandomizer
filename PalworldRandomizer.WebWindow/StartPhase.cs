namespace PalworldRandomizer.WebWindow;

/// <summary>
/// The phases of the start that end outside the page. The host script names those that end in the page.
/// </summary>
public enum StartPhase {
    /// <summary>
    /// The runtime started and runs the entry point.
    /// </summary>
    MainStarted,

    /// <summary>
    /// The window is open and starts its web view.
    /// </summary>
    WindowOpened,

    /// <summary>
    /// The app below the UI started and drew its window as the first update.
    /// </summary>
    AppStarted,
}