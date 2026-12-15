using System.ComponentModel;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.Symbols;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The widget of one entry of the tab strip. A tab shows its symbol, its title and its close button and follows the
/// tab's changes, an Undo item shows the undo symbol and the word Undo and follows the language, and the plus shows the
/// add symbol.
/// </summary>
internal sealed class StripEntryWidget : IDisposable {
    /// <summary>
    /// The CSS class of every entry, which the style sheet's strip section styles.
    /// </summary>
    private const string EntryCssClass = "strip-entry";

    /// <summary>
    /// The CSS class of a label that shows a character of the Fluent symbol font.
    /// </summary>
    private const string SymbolCssClass = "strip-symbol";

    /// <summary>
    /// The CSS class of a tab's close button.
    /// </summary>
    private const string CloseButtonCssClass = "strip-close";

    /// <summary>
    /// The key of the word Undo in the interface texts.
    /// </summary>
    private const string UndoKey = "UndoClosedTab";

    /// <summary>
    /// The space between the symbol, the text and the close button, in pixels.
    /// </summary>
    private const int Spacing = 8;

    /// <summary>
    /// The label of the entry's symbol.
    /// </summary>
    private readonly Gtk.Label symbolLabel = Gtk.Label.New(string.Empty);

    /// <summary>
    /// The label of the tab's title or of the word Undo.
    /// </summary>
    private readonly Gtk.Label textLabel = Gtk.Label.New(string.Empty);

    /// <summary>
    /// The symbol character and the text that the entry shows now.
    /// </summary>
    private readonly Func<(string Symbol, string Text)> content;

    /// <summary>
    /// Stops following the tab or the language.
    /// </summary>
    private readonly Action stopFollowing;

    /// <summary>
    /// Builds the widget of <paramref name="entry"/> with its symbol from <paramref name="symbols"/> and its texts from
    /// <paramref name="texts"/>. A tab's close button reports its click to <paramref name="strip"/>.
    /// </summary>
    public StripEntryWidget(StripEntry entry, ITabStrip strip, ISymbolCharacters symbols, ILocalizedTexts texts) {
        Entry = entry;
        Widget.AddCssClass(EntryCssClass);
        symbolLabel.AddCssClass(SymbolCssClass);
        Widget.Append(symbolLabel);

        switch (entry.Kind) {
            case StripEntryKind.Tab:
                content = () => (symbols.TabCharacter(entry.Tab!), entry.Tab!.Title);
                Widget.Append(textLabel);
                Widget.Append(CloseButton(strip, symbols));
                entry.Tab!.PropertyChanged += OnTabChanged;
                stopFollowing = () => entry.Tab!.PropertyChanged -= OnTabChanged;
                break;
            case StripEntryKind.ClosedTab:
                content = () => (symbols.ArrowUndo, texts[UndoKey]);
                Widget.Append(textLabel);
                texts.LanguageChanged += OnLanguageChanged;
                stopFollowing = () => texts.LanguageChanged -= OnLanguageChanged;
                break;
            default:
                content = () => (symbols.Add, string.Empty);
                stopFollowing = static () => { };
                break;
        }

        ShowContent();
    }

    /// <summary>
    /// Raised when the entry shows another symbol or text, after which it may need another size.
    /// </summary>
    public event EventHandler? ContentChanged;

    /// <summary>
    /// The entry that the widget shows.
    /// </summary>
    public StripEntry Entry { get; }

    /// <summary>
    /// The widget, which the strip puts at the entry's place.
    /// </summary>
    public Gtk.Box Widget { get; } = Gtk.Box.New(Gtk.Orientation.Horizontal, Spacing);

    /// <summary>
    /// Stops following the tab or the language.
    /// </summary>
    public void Dispose() => stopFollowing();

    /// <summary>
    /// A close button that shows the dismiss symbol and reports its click to <paramref name="strip"/> as a press on
    /// the entry's close button. Like the entries, it takes no focus.
    /// </summary>
    private Gtk.Button CloseButton(ITabStrip strip, ISymbolCharacters symbols) {
        var label = Gtk.Label.New(symbols.Dismiss);
        label.AddCssClass(SymbolCssClass);
        var button = Gtk.Button.New();
        button.SetChild(label);
        button.AddCssClass(CloseButtonCssClass);
        button.SetFocusable(false);
        button.OnClicked += (_, _) => strip.PressCloseButton(Entry);
        return button;
    }

    /// <summary>
    /// Shows the entry's texts anew when a property of its tab changes.
    /// </summary>
    private void OnTabChanged(object? sender, PropertyChangedEventArgs change) => ShowContent();

    /// <summary>
    /// Shows the entry's texts anew when the language changes.
    /// </summary>
    private void OnLanguageChanged(object? sender, EventArgs change) => ShowContent();

    /// <summary>
    /// Puts the entry's symbol character and text into its labels and raises <see cref="ContentChanged"/>.
    /// </summary>
    private void ShowContent() {
        (string symbol, string text) = content();
        symbolLabel.SetText(symbol);
        textLabel.SetText(text);
        ContentChanged?.Invoke(this, EventArgs.Empty);
    }
}