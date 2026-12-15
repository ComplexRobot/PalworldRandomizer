using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Errors;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ToastDisplay;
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
    public required ILocalizedTexts Texts { get; init; }

    /// <summary>
    /// The toasts on screen.
    /// </summary>
    public required IToastList Toasts { get; init; }

    /// <summary>
    /// The shell input, which takes the keys and mouse buttons that the UI reports.
    /// </summary>
    public required Input.IShellInput ShellInput { get; init; }

    /// <summary>
    /// The rows of the language drop-down, with the check mark on the selected language.
    /// </summary>
    public required ILanguageRows LanguageRows { get; init; }

    /// <summary>
    /// The character of each symbol a UI shows, in the Fluent symbol font.
    /// </summary>
    public required ISymbolCharacters SymbolCharacters { get; init; }

    /// <summary>
    /// The window as a tree of elements, which a UI draws and reports input to.
    /// </summary>
    public required WindowElement Window { get; init; }
}