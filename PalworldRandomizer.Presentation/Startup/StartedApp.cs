using PalworldRandomizer.Localization;
using PalworldRandomizer.Notifications;
using PalworldRandomizer.Presentation.Errors;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Startup;

/// <summary>
/// The parts of the started app that a UI shows and reports to, one member each.
/// </summary>
public sealed class StartedApp {
    /// <summary>
    /// The app shell.
    /// </summary>
    public required IShellViewModel Shell { get; init; }

    /// <summary>
    /// The error report, which takes each exception that the UI does not handle.
    /// </summary>
    public required IErrorReport ErrorReport { get; init; }

    /// <summary>
    /// The interface texts in the selected language.
    /// </summary>
    public required ITexts Texts { get; init; }

    /// <summary>
    /// The toasts to show.
    /// </summary>
    public required IToasts Toasts { get; init; }
}