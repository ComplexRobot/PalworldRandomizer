namespace PalworldRandomizer.Photino;

/// <summary>
/// The kinds of the messages that the page's host script hands the app through Photino, each named by the tag that
/// starts the message.
/// </summary>
internal enum HostMessageKind {
    /// <summary>
    /// The page shows its splash.
    /// </summary>
    Shown,

    /// <summary>
    /// The page started the renderer and takes updates.
    /// </summary>
    Ready,

    /// <summary>
    /// A report of the renderer, whose text follows the tag.
    /// </summary>
    Report,

    /// <summary>
    /// An error that the page met, whose text follows the tag.
    /// </summary>
    Error,

    /// <summary>
    /// A phase of the start that ended in the page, whose name and time follow the tag.
    /// </summary>
    Phase,

    /// <summary>
    /// The minimize button was pressed.
    /// </summary>
    Minimize,

    /// <summary>
    /// The maximize button was pressed.
    /// </summary>
    Maximize,

    /// <summary>
    /// The close button was pressed.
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