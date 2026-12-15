namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// The window that holds the tab strip, which a double-click on empty strip space switches between maximized and
/// normal. A UI's window implements it with its framework's window state.
/// </summary>
public interface IMaximizableWindow {
    /// <summary>
    /// Whether the window is maximized. Setting it to true maximizes the window, and setting it to false makes the
    /// window normal.
    /// </summary>
    bool IsMaximized { get; set; }
}