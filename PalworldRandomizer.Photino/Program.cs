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
        PhotinoWindow window = FramelessWindow.Make(_title, static () =>
            FolderSettingsStorage.AppDataFolder(_webViewFolder));
        window.WindowCreated += static (_, _) => StartLog.End(StartPhase.WindowOpened);
        PageSender sender = new(window);
        Lazy<RunningApp> app = new(() => new(sender));
        _ = window.RegisterWebMessageReceivedHandler(new HostChannel(window, sender, app).Receive);
        WindowButtonSide side = OperatingSystem.IsMacOS() ? WindowButtonSide.Left : WindowButtonSide.Right;
        PageScheme.Serve(window, $"{_pageAddress}{side}", new PageFiles(typeof(Program).Assembly).Open);
        PlantFault(Environment.GetEnvironmentVariable("PALWORLD_TRIAL_FAULT") ?? "", window, app);
        window.WaitForClose();

        if (app.IsValueCreated) {
            app.Value.Dispose();
        }
    }

    /// <summary>
    /// Plants the fault of the failure trial of the start check: an exit after 4 seconds, an error in the error log
    /// after 5 seconds, or an update that the renderer cannot read after 5 seconds.
    /// </summary>
    private static void PlantFault(string fault, PhotinoWindow window, Lazy<RunningApp> app) {
        switch (fault) {
            case "EarlyExit":
                _ = Task.Delay(4000).ContinueWith(static _ => Environment.Exit(1), TaskScheduler.Default);
                break;
            case "LateError":
                _ = Task.Delay(5000).ContinueWith(
                    _ => app.Value.Run(static link => link.ReportError("A late error that the failure trial planted")),
                    TaskScheduler.Default);
                break;
            case "BadState":
                _ = Task.Delay(5000).ContinueWith(
                    _ => window.SendWebMessage("Update:{\"Kind\":\"a planted bad update\""), TaskScheduler.Default);
                break;
        }
    }
}