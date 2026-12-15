namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// The place of an entry in the tab strip, measured from the strip's top left corner.
/// </summary>
/// <param name="Entry">The entry.</param>
/// <param name="Left">The distance of the entry's left side from the strip's left side.</param>
/// <param name="Top">The distance of the entry's top from the strip's top.</param>
/// <param name="Width">The width of the entry.</param>
/// <param name="Height">The height of the entry.</param>
public readonly record struct EntryPlace(StripEntry Entry, double Left, double Top, double Width, double Height);