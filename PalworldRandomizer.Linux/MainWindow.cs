using PalworldRandomizer.Presentation.Startup;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The window of the GTK app: a header bar with GTK's window buttons above the <see cref="PageArea"/>.
/// </summary>
internal static class MainWindow {
    /// <summary>
    /// The key of the window's title in the interface texts.
    /// </summary>
    private const string TitleKey = "WindowTitle";

    /// <summary>
    /// The window of <paramref name="application"/> on the started app <paramref name="started"/>, titled with the
    /// text <see cref="TitleKey"/> of its texts, with a header bar above its content column, which holds the
    /// <see cref="PageArea"/>.
    /// </summary>
    public static Gtk.ApplicationWindow Build(Gtk.Application application, StartedApp started) {
        var window = Gtk.ApplicationWindow.New(application);
        window.SetTitle(started.Texts[TitleKey]);
        window.SetTitlebar(Gtk.HeaderBar.New());
        var pageArea = PageArea.Build();
        var content = Gtk.Box.New(Gtk.Orientation.Vertical, 0);
        content.Append(pageArea.Area);
        window.SetChild(content);
        return window;
    }
}