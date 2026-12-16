namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// The systems whose shortcut keys differ, in the desktop app and in a web browser alike.
/// </summary>
public enum ShortcutSystem {
    /// <summary>
    /// macOS, where the tab keys take Command.
    /// </summary>
    MacOS,

    /// <summary>
    /// Windows, Linux and every other system that is not macOS, where the tab keys take Control.
    /// </summary>
    WindowsAndLinux,
}