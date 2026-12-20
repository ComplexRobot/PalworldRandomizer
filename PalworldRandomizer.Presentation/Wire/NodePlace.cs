namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// The place of a drawn entry of a tab strip, measured from the strip's top left corner, as an update sends it.
/// </summary>
/// <param name="Node">The drawn entry.</param>
/// <param name="Left">The distance of the entry's left side from the strip's left side.</param>
/// <param name="Top">The distance of the entry's top from the strip's top.</param>
/// <param name="Width">The width of the entry.</param>
/// <param name="Height">The height of the entry.</param>
public readonly record struct NodePlace(int Node, double Left, double Top, double Width, double Height);