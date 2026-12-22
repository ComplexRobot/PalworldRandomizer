namespace PalworldRandomizer.Photino;

/// <summary>
/// The kinds of the messages that the app hands the page's host script through Photino, each named by the tag that
/// starts the message.
/// </summary>
internal enum PageMessageKind {
    /// <summary>
    /// An update for the renderer, whose text follows the tag.
    /// </summary>
    Update,

    /// <summary>
    /// The accessible name of a window button. The kind of the message that the button sends follows the tag, and after
    /// a space the name.
    /// </summary>
    ButtonName,
}