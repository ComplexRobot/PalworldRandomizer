namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// What the UI measured of the tab strip.
/// </summary>
/// <param name="Width">The width of the strip.</param>
/// <param name="EntrySizes">The size each entry needs, in the order of the entries.</param>
/// <param name="WindowButtonsLeft">The room for the window buttons at the left end of the first row.</param>
/// <param name="WindowButtonsRight">The room for the window buttons at the right end of the first row.</param>
/// <param name="LeadingWidth">The width of the content before the first tab, in the first row.</param>
/// <param name="TrailingWidth">The width of the content at the right end of the first row.</param>
public sealed record StripMeasurement(double Width, IReadOnlyList<EntrySize> EntrySizes, double WindowButtonsLeft,
    double WindowButtonsRight, double LeadingWidth, double TrailingWidth);