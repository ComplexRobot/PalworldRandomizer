namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// The ways in which a container puts its children.
/// </summary>
public enum ContainerDirection {
    /// <summary>
    /// Side by side, the first at the left.
    /// </summary>
    Horizontal,

    /// <summary>
    /// One under another, the first at the top.
    /// </summary>
    Vertical,

    /// <summary>
    /// Over one another in the same space, the first at the bottom.
    /// </summary>
    Layers,
}