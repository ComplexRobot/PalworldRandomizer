using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Symbols;

namespace PalworldRandomizer.Presentation.Elements.Tree;

/// <summary>
/// The buttons that minimize, maximize and restore, and close the window of a host whose system gives it none.
/// </summary>
public sealed class WindowButtons {
    /// <summary>
    /// The key of the accessible name of the button that minimizes the window.
    /// </summary>
    private const string _minimizeButtonNameKey = "MinimizeButtonName";

    /// <summary>
    /// The key of the accessible name of the button that maximizes and restores the window.
    /// </summary>
    private const string _maximizeButtonNameKey = "MaximizeButtonName";

    /// <summary>
    /// The key of the accessible name of the button that closes the window.
    /// </summary>
    private const string _closeButtonNameKey = "CloseWindowButtonName";

    /// <summary>
    /// Builds the buttons of <paramref name="window"/> with the symbols of <paramref name="symbols"/> and names that
    /// follow the language of <paramref name="texts"/>.
    /// </summary>
    public WindowButtons(IHostWindow window, ILocalizedTexts texts, ISymbolCharacters symbols) => Row = new() {
        Role = ElementRole.WindowButtons,
        Direction = ContainerDirection.Horizontal,
        Children = [
            Button(window.Minimize, symbols.Subtract, _minimizeButtonNameKey, texts),
            Button(() => window.IsMaximized = !window.IsMaximized, symbols.Maximize, _maximizeButtonNameKey, texts),
            Button(window.Close, symbols.Dismiss, _closeButtonNameKey, texts),
        ],
    };

    /// <summary>
    /// The container of the buttons, in the order minimize, maximize, close.
    /// </summary>
    public ContainerElement Row { get; }

    /// <summary>
    /// The button with the symbol <paramref name="character"/> that runs <paramref name="act"/>, named by the text of
    /// <paramref name="nameKey"/> in the current language.
    /// </summary>
    private static ButtonElement Button(Action act, string character, string nameKey, ILocalizedTexts texts) {
        ButtonElement button = new(act) {
            Role = ElementRole.WindowButton,
            AccessibleName = texts[nameKey],
            Content = new SymbolElement { Character = character },
        };
        texts.LanguageChanged += (_, _) => button.AccessibleName = texts[nameKey];
        return button;
    }
}