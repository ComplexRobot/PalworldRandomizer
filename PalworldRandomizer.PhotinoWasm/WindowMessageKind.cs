namespace PalworldRandomizer.PhotinoWasm;

/// <summary>
/// What a message of the page asks the window for or reports.
/// </summary>
internal enum WindowMessageKind {
    /// <summary>
    /// Minimizes the window.
    /// </summary>
    Minimize,

    /// <summary>
    /// Maximizes the window, or restores it when it is maximized.
    /// </summary>
    Maximize,

    /// <summary>
    /// Closes the window.
    /// </summary>
    Close,

    /// <summary>
    /// Moves the window by the distance in X and Y.
    /// </summary>
    Move,

    /// <summary>
    /// Reports an uncaught error of the page, whose text is in Text.
    /// </summary>
    Error,

    /// <summary>
    /// Reports that the renderer drew its first update and closed the splash.
    /// </summary>
    Drawn,

    /// <summary>
    /// Reports a key or mouse button that reached the page, named in Text.
    /// </summary>
    Key,
}