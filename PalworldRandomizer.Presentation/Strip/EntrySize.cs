namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// The size that an entry of the tab strip needs, as the UI measured it.
/// </summary>
/// <param name="Width">The width the entry needs.</param>
/// <param name="Height">The height the entry needs.</param>
public readonly record struct EntrySize(double Width, double Height);