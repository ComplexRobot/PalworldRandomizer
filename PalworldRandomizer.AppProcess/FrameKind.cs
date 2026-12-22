namespace PalworldRandomizer.AppProcess;

/// <summary>
/// The kind of a frame between the desktop host and the app's .NET process.
/// </summary>
internal enum FrameKind {
    /// <summary>
    /// A report message of the renderer, from the host to the app.
    /// </summary>
    Report,

    /// <summary>
    /// The text of an error that the page met, from the host to the app.
    /// </summary>
    Error,

    /// <summary>
    /// Whether the window is maximized now, as <c>true</c> or <c>false</c>, from the host to the app.
    /// </summary>
    Maximized,

    /// <summary>
    /// An update message, from the app to the host.
    /// </summary>
    Update,

    /// <summary>
    /// Tells the host to minimize the window.
    /// </summary>
    Minimize,

    /// <summary>
    /// Tells the host to maximize the window.
    /// </summary>
    Maximize,

    /// <summary>
    /// Tells the host to make the maximized window normal.
    /// </summary>
    Restore,

    /// <summary>
    /// Tells the host to close the window.
    /// </summary>
    Close,
}