using Avalonia;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// A window that draws its buttons over the first row of the tab strip that it holds, and gives the room that the
/// strip keeps free for them.
/// </summary>
public interface IWindowButtonsHost {
    /// <summary>
    /// The room to keep free for the window buttons at the two ends of the strip's first row, as its left and right
    /// sides.
    /// </summary>
    Thickness WindowButtonsRoom { get; }
}