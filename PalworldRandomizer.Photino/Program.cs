using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.WebWindow;
using Photino.NET;

namespace PalworldRandomizer.Photino;

/// <summary>
/// The entry point of the desktop app on Photino.
/// </summary>
internal static class Program {
    /// <summary>
    /// The title of the window.
    /// </summary>
    private const string _title = "Palworld Randomizer";

    /// <summary>
    /// The name of the folder in the app data folder that holds the folders of the web view on Windows.
    /// </summary>
    private const string _webViewFolder = "WebView";

    /// <summary>
    /// The address of the page, relative to its folder, up to the side of the window buttons.
    /// </summary>
    private const string _pageAddress = "index.html?buttons=";

    /// <summary>
    /// Opens the frameless window on the page, with the window buttons on the side of the system, and runs the window
    /// until it closes. The app starts once the page shows its splash, because an earlier start takes processor time
    /// from the web view and delays the splash by more than the UI gains. The page and its files come from the
    /// resources of this assembly.
    /// </summary>
    [STAThread]
    public static void Main() {
        StartLog.End(StartPhase.MainStarted);
        Thread.Sleep(OperatingSystem.IsMacOS() ? 2000 : 80);
        PhotinoWindow window = FramelessWindow.Make(_title, static () =>
            FolderSettingsStorage.AppDataFolder(_webViewFolder));
        window.WindowCreated += static (_, _) => StartLog.End(StartPhase.WindowOpened);
        PageSender sender = new(window);
        WindowFrame frame = new(window);
        Lazy<RunningApp> app = new(() => new(sender, frame));
        _ = window.RegisterWebMessageReceivedHandler(new HostChannel(frame, sender, app).Receive);
        WindowButtonSide side = OperatingSystem.IsMacOS() ? WindowButtonSide.Left : WindowButtonSide.Right;
        PageScheme.Serve(window, $"{_pageAddress}{side}", new PageFiles(typeof(Program).Assembly).Open);
        window.WaitForClose();

        if (app.IsValueCreated) {
            app.Value.Dispose();
        }
    }
}