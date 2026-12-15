using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The entry point of the GTK app on the Linux desktop.
/// </summary>
internal static class Program {
    /// <summary>
    /// The folder beside the executable that holds the font files and their licences.
    /// </summary>
    private const string FontFolder = "Fonts";

    /// <summary>
    /// The pattern that the names of the font files in <see cref="FontFolder"/> match.
    /// </summary>
    private const string FontFilePattern = "*.ttf";

    /// <summary>
    /// The style sheet beside the executable.
    /// </summary>
    private const string StyleSheetFile = "Style.css";

    /// <summary>
    /// Runs the GTK application on GLib's main loop until its window closes.
    /// </summary>
    /// <returns>The exit code of the GTK application.</returns>
    public static int Main() {
        var application = Gtk.Application.New(null, Gio.ApplicationFlags.DefaultFlags);
        application.OnActivate += (_, _) => Activate(application);
        return application.RunWithSynchronizationContext(null);
    }

    /// <summary>
    /// Adds the fonts, starts the app below the UI with its settings files in the app data folder and its errors in
    /// <c>error-log.txt</c>, and hands each exception that escapes GLib's main loop to the start's error report. Then
    /// builds the <see cref="MainWindow"/> on the start's result, gives its display the style sheet and shows it.
    /// </summary>
    private static void Activate(Gtk.Application application) {
        AddFonts();
        StartedApp started = new AppStart().Start(FolderSettingsStorage.InAppData(), new AppDataErrorLog());
        GLib.UnhandledException.SetHandler(started.ErrorReport.Report);
        Gtk.ApplicationWindow window = MainWindow.Build(application, started);
        AddStyleSheet(window.GetDisplay());
        window.Present();
    }

    /// <summary>
    /// Adds every font file of <see cref="FontFolder"/> to Pango's default font map, which GTK draws its text with.
    /// </summary>
    /// <exception cref="InvalidOperationException">Pango did not add one of the files.</exception>
    private static void AddFonts() {
        PangoCairo.Module.Initialize();
        Pango.FontMap fontMap = PangoCairo.Functions.FontMapGetDefault();
        Directory.GetFiles(Path.Combine(AppContext.BaseDirectory, FontFolder), FontFilePattern).ToList()
            .ForEach(path => AddFont(fontMap, path));
    }

    /// <summary>
    /// Adds the font file at <paramref name="path"/> to <paramref name="fontMap"/>.
    /// </summary>
    /// <exception cref="InvalidOperationException">Pango did not add the file.</exception>
    private static void AddFont(Pango.FontMap fontMap, string path) {
        if (!fontMap.AddFontFile(path)) {
            throw new InvalidOperationException($"Pango did not add the font file {path}.");
        }
    }

    /// <summary>
    /// Applies <see cref="StyleSheetFile"/> to every window on <paramref name="display"/>, over GTK's theme.
    /// </summary>
    private static void AddStyleSheet(Gdk.Display display) {
        var styleSheet = Gtk.CssProvider.New();
        styleSheet.LoadFromPath(Path.Combine(AppContext.BaseDirectory, StyleSheetFile));
        Gtk.StyleContext.AddProviderForDisplay(display, styleSheet, Gtk.Constants.STYLE_PROVIDER_PRIORITY_APPLICATION);
    }
}