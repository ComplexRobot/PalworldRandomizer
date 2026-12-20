namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// The size that a drawn entry of a tab strip needs, as a renderer measured it, with the node of the entry.
/// </summary>
/// <param name="Node">The drawn entry.</param>
/// <param name="Width">The width the entry needs.</param>
/// <param name="Height">The height the entry needs.</param>
public readonly record struct MeasuredEntry(int Node, double Width, double Height);