using Nito.AsyncEx;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.Presentation.Wire;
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
    /// until it closes. The app starts on a thread of its own once the page shows its splash, because an earlier start
    /// takes processor time from the web view and delays the splash by more than the UI gains. The page and its files
    /// come from the app's resources. Ends the process with the error when the app does not start.
    /// </summary>
    [STAThread]
    public static void Main() {
        StartLog.End(StartPhase.MainStarted);
        using AsyncContextThread appThread = new();
        PhotinoWindow window = FramelessWindow.Make(_title, FolderSettingsStorage.AppDataFolder(_webViewFolder));
        PageSender sender = new(window);
        TaskCompletionSource pageShown = new(TaskCreationOptions.RunContinuationsAsynchronously);
        Task<RendererLink> link = appThread.Factory.Run(async () => {
            await pageShown.Task;
            return StartApp(sender);
        });
        _ = link.ContinueWith(static failed => Environment.FailFast("The app did not start.", failed.Exception),
            CancellationToken.None, TaskContinuationOptions.OnlyOnFaulted, TaskScheduler.Default);
        PageFiles files = new(typeof(Program).Assembly);
        WindowButtonSide side = OperatingSystem.IsMacOS() ? WindowButtonSide.Left : WindowButtonSide.Right;
        window.WindowCreated += static (_, _) => StartLog.End(StartPhase.WindowOpened);
        HostChannel channel = new(window, sender, appThread, link, pageShown);
        _ = window.RegisterWebMessageReceivedHandler(channel.Receive);
        PageScheme.Serve(window, $"{_pageAddress}{side}", files.Open);
        window.WaitForClose();
    }

    /// <summary>
    /// Starts the app with its settings in files and its errors in <c>error-log.txt</c>, and draws its window through
    /// <paramref name="sender"/>, which keeps the updates until the page takes them.
    /// </summary>
    private static RendererLink StartApp(PageSender sender) {
        StartedApp started = new AppStart().Start(FolderSettingsStorage.InAppData(), new AppDataErrorLog());
        SendButtonNames(started.Window, sender);
        started.Window.Changed += (_, _) => SendButtonNames(started.Window, sender);
        RendererLink link = new(started, update => sender.Send(PageMessageKind.Update, update));
        link.Draw();
        StartLog.End(StartPhase.AppStarted);
        return link;
    }

    /// <summary>
    /// Hands the page through <paramref name="sender"/> the accessible name of each window button from
    /// <paramref name="window"/>.
    /// </summary>
    private static void SendButtonNames(WindowElement window, PageSender sender) {
        sender.Send(PageMessageKind.ButtonName, $"{HostMessageKind.Minimize} {window.MinimizeButtonName}");
        sender.Send(PageMessageKind.ButtonName, $"{HostMessageKind.Maximize} {window.MaximizeButtonName}");
        sender.Send(PageMessageKind.ButtonName, $"{HostMessageKind.Close} {window.CloseButtonName}");
    }
}