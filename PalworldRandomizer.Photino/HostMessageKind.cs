namespace PalworldRandomizer.Photino;

/// <summary>
/// The kinds of the messages that the page's host script hands the app through Photino, each named by the tag that
/// starts the message.
/// </summary>
internal enum HostMessageKind {
    /// <summary>
    /// An error that the page met, whose text follows the tag.
    /// </summary>
    Error,

    /// <summary>
    /// A phase of the start that ended in the page, whose name and time follow the tag.
    /// </summary>
    Phase,

    /// <summary>
    /// The page asks to minimize the window.
    /// </summary>
    Minimize,

    /// <summary>
    /// The page asks to maximize the window, or to restore it when it is maximized.
    /// </summary>
    ToggleMaximized,

    /// <summary>
    /// The page asks to close the window, which ends the app.
    /// </summary>
    Close,

    /// <summary>
    /// The left button went down on the move area or a resize handle. The point on the screen follows the tag, and then
    /// the names of the edges that the drag moves, none on the move area.
    /// </summary>
    DragStart,

    /// <summary>
    /// The pointer that went down on the move area or a resize handle moved to the point on the screen that follows the
    /// tag.
    /// </summary>
    DragTo,
}