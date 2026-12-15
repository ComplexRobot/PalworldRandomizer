using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Errors;
using PalworldRandomizer.Presentation.ToastDisplay;

namespace PalworldRandomizer.Presentation.Startup;

/// <summary>
/// The parts of the started app that a UI shows and reports to, one member each.
/// </summary>
public sealed class StartedApp {
    /// <summary>
    /// The error report, which takes each exception that the UI does not handle.
    /// </summary>
    public required IErrorReport ErrorReport { get; init; }

    /// <summary>
    /// The toasts on screen.
    /// </summary>
    public required IToastList Toasts { get; init; }

    /// <summary>
    /// The shell input, which takes the keys and mouse buttons that the UI reports.
    /// </summary>
    public required Input.IShellInput ShellInput { get; init; }

    /// <summary>
    /// The window as a tree of elements, which a UI draws and reports input to.
    /// </summary>
    public required WindowElement Window { get; init; }
}