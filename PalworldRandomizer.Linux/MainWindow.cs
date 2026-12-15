using PalworldRandomizer.Localization;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The window of the GTK app: a header bar with GTK's window buttons above an empty page area.
/// </summary>
internal static class MainWindow {
    /// <summary>
    /// The key of the window's title in the interface texts.
    /// </summary>
    private const string TitleKey = "WindowTitle";

    /// <summary>
    /// The window of <paramref name="application"/>, titled with the text <see cref="TitleKey"/> of
    /// <paramref name="texts"/>.
    /// </summary>
    public static Gtk.ApplicationWindow Build(Gtk.Application application, ITexts texts) {
        var window = Gtk.ApplicationWindow.New(application);
        window.SetTitle(texts[TitleKey]);
        window.SetTitlebar(Gtk.HeaderBar.New());
        window.SetChild(Gtk.Box.New(Gtk.Orientation.Vertical, 0));
        return window;
    }
}