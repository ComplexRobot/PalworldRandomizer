namespace PalworldRandomizer.Photino;

/// <summary>
/// The kinds of the messages that the page's host script hands the app through Photino, each named by the tag that
/// starts the message.
/// </summary>
internal enum HostMessageKind {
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
    /// The left button went down on the move area, at the point on the screen that follows the tag.
    /// </summary>
    MoveStart,

    /// <summary>
    /// The pointer that went down on the move area moved to the point on the screen that follows the tag.
    /// </summary>
    MoveTo,

    /// <summary>
    /// Diagnostic only: a step of the page's start, whose milliseconds since 1970 and name follow the tag.
    /// </summary>
    Timing,
}