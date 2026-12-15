using PalworldRandomizer.Presentation.Symbols;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The header bar that the window takes as its title bar. From left to right it holds the app icon, the place of the
/// tab strip, the place of the language drop-down and the settings button, the move handle and GTK's window buttons.
/// </summary>
internal static class HeaderBar {
    /// <summary>
    /// The size of the app icon in pixels, that of a tab's symbol.
    /// </summary>
    private const int AppIconSize = 20;

    /// <summary>
    /// The window buttons in GTK's decoration layout: none at the left, and minimize, maximize and close at the right.
    /// </summary>
    private const string WindowButtonsLayout = ":minimize,maximize,close";

    /// <summary>
    /// The name of the pointer's shape over the move handle.
    /// </summary>
    private const string MoveCursor = "move";

    /// <summary>
    /// The style class of the header bar.
    /// </summary>
    private const string BarClass = "header-bar";

    /// <summary>
    /// The style class of each part of the header bar that keeps to the first row of the tab strip.
    /// </summary>
    private const string FirstRowClass = "first-row";

    /// <summary>
    /// The style class of the app icon.
    /// </summary>
    private const string AppIconClass = "app-icon";

    /// <summary>
    /// The style class of the place of the language drop-down and the settings button.
    /// </summary>
    private const string LanguageAndSettingsClass = "language-and-settings";

    /// <summary>
    /// The style class of the move handle.
    /// </summary>
    private const string MoveHandleClass = "move-handle";

    /// <summary>
    /// The style class of a text drawn in the Fluent symbol font.
    /// </summary>
    private const string SymbolClass = "symbol";

    /// <summary>
    /// Builds the header bar, whose move handle shows the symbol ArrowMove of <paramref name="symbols"/>.
    /// </summary>
    /// <returns>
    /// The header bar and its two places, each an empty row: <c>Strip</c>, which takes the tab strip and the width
    /// the other parts leave, and <c>LanguageAndSettings</c>, which takes the language drop-down and the settings
    /// button.
    /// </returns>
    public static (Gtk.Widget Bar, Gtk.Box Strip, Gtk.Box LanguageAndSettings) Build(ISymbolCharacters symbols) {
        var strip = Gtk.Box.New(Gtk.Orientation.Horizontal, 0);
        strip.SetHexpand(true);
        var languageAndSettings = Gtk.Box.New(Gtk.Orientation.Horizontal, 0);
        languageAndSettings.AddCssClass(LanguageAndSettingsClass);
        var bar = Gtk.Box.New(Gtk.Orientation.Horizontal, 0);
        bar.AddCssClass(BarClass);
        bar.Append(InFirstRow(AppIcon()));
        bar.Append(strip);
        bar.Append(InFirstRow(languageAndSettings));
        bar.Append(InFirstRow(MoveHandle(symbols.ArrowMove)));
        bar.Append(InFirstRow(WindowButtons()));
        return (bar, strip, languageAndSettings);
    }

    /// <summary>
    /// Puts <paramref name="part"/> at the top of the header bar, in the height of the strip's first row.
    /// </summary>
    /// <returns><paramref name="part"/>.</returns>
    private static Gtk.Widget InFirstRow(Gtk.Widget part) {
        part.SetValign(Gtk.Align.Start);
        part.AddCssClass(FirstRowClass);
        return part;
    }

    /// <summary>
    /// The app icon, drawn at <see cref="AppIconSize"/>.
    /// </summary>
    private static Gtk.Image AppIcon() {
        var icon = Gtk.Image.NewFromPaintable(PictureLoader.AppIcon());
        icon.SetPixelSize(AppIconSize);
        icon.AddCssClass(AppIconClass);
        return icon;
    }

    /// <summary>
    /// The move handle, which shows <paramref name="symbol"/> and moves the window while the left mouse button drags
    /// it.
    /// </summary>
    private static Gtk.WindowHandle MoveHandle(string symbol) {
        var symbolText = Gtk.Label.New(symbol);
        symbolText.AddCssClass(SymbolClass);
        var handle = Gtk.WindowHandle.New();
        handle.SetChild(symbolText);
        handle.AddCssClass(MoveHandleClass);
        handle.SetCursorFromName(MoveCursor);
        return handle;
    }

    /// <summary>
    /// GTK's minimize, maximize and close buttons.
    /// </summary>
    private static Gtk.WindowControls WindowButtons() {
        var buttons = Gtk.WindowControls.New(Gtk.PackType.End);
        buttons.SetDecorationLayout(WindowButtonsLayout);
        return buttons;
    }
}