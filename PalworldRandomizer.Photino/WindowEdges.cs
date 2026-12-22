namespace PalworldRandomizer.Photino;

/// <summary>
/// The edges of the window that a drag moves.
/// </summary>
[Flags]
internal enum WindowEdges {
    /// <summary>
    /// No single edge: the drag moves the whole window.
    /// </summary>
    None = 0,

    /// <summary>
    /// The left edge.
    /// </summary>
    Left = 1,

    /// <summary>
    /// The top edge.
    /// </summary>
    Top = 2,

    /// <summary>
    /// The right edge.
    /// </summary>
    Right = 4,

    /// <summary>
    /// The bottom edge.
    /// </summary>
    Bottom = 8,
}