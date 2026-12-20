namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// What a renderer measured of a drawn tab strip. Each measured entry names its node, so that a measurement of entries
/// that the strip no longer shows in that order can be told from a current one.
/// </summary>
/// <param name="Width">The width of the strip.</param>
/// <param name="Entries">The size each drawn entry needs, in the order in which the strip shows them.</param>
/// <param name="WindowButtonsLeft">The room for the window buttons at the left end of the first row.</param>
/// <param name="WindowButtonsRight">The room for the window buttons at the right end of the first row.</param>
/// <param name="LeadingWidth">The width of the node before the first tab, in the first row.</param>
/// <param name="TrailingWidth">The width of the node at the right end of the first row.</param>
public sealed record MeasuredStrip(double Width, IReadOnlyList<MeasuredEntry> Entries, double WindowButtonsLeft,
    double WindowButtonsRight, double LeadingWidth, double TrailingWidth);