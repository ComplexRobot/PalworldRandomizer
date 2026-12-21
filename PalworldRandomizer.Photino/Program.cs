using Nito.AsyncEx;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.Presentation.Wire;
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
    /// The width of the window when it opens, in pixels.
    /// </summary>
    private const int _width = 1000;

    /// <summary>
    /// The height of the window when it opens, in pixels.
    /// </summary>
    private const int _height = 700;

    /// <summary>
    /// The verbosity of Photino's log that writes nothing, so that the messages of the renderer stay out of the output.
    /// </summary>
    private const int _silentLog = 0;

    /// <summary>
    /// Starts the app on a thread of its own with its settings in files and its errors in <c>error-log.txt</c>, serves
    /// the page and its files from the app's resources on the loopback interface, opens the frameless window on the
    /// page with the window buttons on the side of the system, and runs the window until it closes.
    /// </summary>
    [STAThread]
    public static void Main() {
        using AsyncContextThread appThread = new();
        PhotinoWindow window = new() {
            LogVerbosity = _silentLog,
            Title = _title,
            Chromeless = true,
            UseOsDefaultSize = false,
            UseOsDefaultLocation = false,
            Width = _width,
            Height = _height,
            Centered = true,
            ContextMenuEnabled = false,
            DevToolsEnabled = false,
        };
        Task<RendererLink> link = appThread.Factory.Run(() => new RendererLink(
            new AppStart().Start(FolderSettingsStorage.InAppData(), new AppDataErrorLog()), window.SendWebMessage));
        using PageServer server = new(message => Answer(appThread, link, message));
        window.RegisterWebMessageReceivedHandler(new HostChannel(window, appThread, link).Receive);
        window.Load(server.PageAddress(OperatingSystem.IsMacOS() ? WindowButtonSide.Left : WindowButtonSide.Right));
        string fault = Environment.GetEnvironmentVariable("PALWORLD_TRIAL_FAULT") ?? "";
        window.RegisterWindowCreatedHandler((_, _) => PlantFault(fault, window, appThread, link));

        if (fault == "HiddenUI") {
            Thread.Sleep(Timeout.Infinite);
        }

        window.WaitForClose();
    }

    /// <summary>
    /// Plants the fault of a failure trial of the start check once the window exists: an exit after 2 seconds, an
    /// error in the error log after 3 seconds, or an update that the renderer cannot read after 2 seconds.
    /// </summary>
    private static void PlantFault(string fault, PhotinoWindow window, AsyncContextThread appThread,
        Task<RendererLink> link) {
        switch (fault) {
            case "EarlyExit":
                _ = Task.Delay(2000).ContinueWith(_ => Environment.Exit(1), TaskScheduler.Default);
                break;
            case "LateError":
                _ = appThread.Factory.Run(async () => {
                    await Task.Delay(3000);
                    (await link).ReportError("A late error that the failure trial planted");
                });
                break;
            case "BadState":
                _ = Task.Delay(2000).ContinueWith(_ => window.SendWebMessage("{\"Kind\":\"a planted bad update\""),
                    TaskScheduler.Default);
                break;
        }
    }

    /// <summary>
    /// The decision of the app on the query in <paramref name="message"/>, made on the app's thread while the calling
    /// thread waits.
    /// </summary>
    private static string Answer(AsyncContextThread appThread, Task<RendererLink> link, string message) =>
        appThread.Factory.Run(async () => (await link).Answer(message)).GetAwaiter().GetResult();
}