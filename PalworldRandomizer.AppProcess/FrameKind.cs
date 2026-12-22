namespace PalworldRandomizer.AppProcess;

/// <summary>
/// The kinds of the frames between the page of the desktop host and the app's process, which AppFrame.ts of
/// PalworldRandomizer.DomRenderer names alike.
/// </summary>
internal enum FrameKind {
    /// <summary>
    /// A report message of the renderer, from the page to the app.
    /// </summary>
    Report,

    /// <summary>
    /// The text of an error that the page met, from the page to the app.
    /// </summary>
    Error,

    /// <summary>
    /// Whether the window is maximized now, as <c>true</c> or <c>false</c>, from the page to the app.
    /// </summary>
    Maximized,

    /// <summary>
    /// An update message, from the app to the page.
    /// </summary>
    Update,

    /// <summary>
    /// Tells the page to minimize the window.
    /// </summary>
    Minimize,

    /// <summary>
    /// Tells the page to maximize the window.
    /// </summary>
    Maximize,

    /// <summary>
    /// Tells the page to make the maximized window normal.
    /// </summary>
    Restore,

    /// <summary>
    /// Tells the page to close the window.
    /// </summary>
    Close,
}