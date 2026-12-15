using PalworldRandomizer.Presentation.Input;

namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// Hands a UI's report of a released pointer button to an <see cref="ITabStrip"/>.
/// </summary>
public static class TabStripPointer {
    /// <summary>
    /// Hands <paramref name="strip"/> the release of <paramref name="button"/> at <paramref name="point"/> over
    /// <paramref name="entry"/>, or over no entry when it is null. A release of the middle button over an entry goes
    /// to the strip as a middle click on that entry first.
    /// </summary>
    public static void ReleaseButton(this ITabStrip strip, PointerButton button, StripPoint point,
        StripEntry? entry) {
        if (button == PointerButton.Middle && entry != null) {
            strip.MiddleClick(entry);
        }

        strip.Release(point, entry);
    }
}