namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// A point in the tab strip, measured from the strip's top left corner.
/// </summary>
/// <param name="Left">The distance of the point from the strip's left side.</param>
/// <param name="Top">The distance of the point from the strip's top.</param>
public readonly record struct StripPoint(double Left, double Top);