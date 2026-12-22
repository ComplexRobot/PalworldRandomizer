using System.Diagnostics;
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
        StartTimeline timeline = new();
        timeline.Mark("Main");
        string variant = Environment.GetEnvironmentVariable("PHOTINO_VARIANT") ?? "";

        if (variant.Contains("prefetch", StringComparison.Ordinal)) {
            RuntimePrefetch.Start(timeline);
        }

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
            ContextMenuEnabled = variant.Contains("noreload", StringComparison.Ordinal),
            DevToolsEnabled = variant.Contains("noreload", StringComparison.Ordinal),
            NotificationsEnabled = !variant.Contains("nonotify", StringComparison.Ordinal),
        };

        if (variant.Contains("reload1", StringComparison.Ordinal)) {
            window.ContextMenuEnabled = true;
        }

        string flags = Environment.GetEnvironmentVariable("PHOTINO_FLAGS") ?? "";

        if (flags.Length > 0) {
            window.BrowserControlInitParameters = flags;
        }

        if (variant.Contains("args", StringComparison.Ordinal)) {
            window.BrowserControlInitParameters = "--no-proxy-server --disable-background-networking "
                + "--disable-component-update --no-first-run --disable-sync --disable-extensions "
                + "--disable-features=msSmartScreenProtection";
        }

        if (variant.Contains("bare", StringComparison.Ordinal)) {
            window.WindowCreating += (_, _) => timeline.Mark("window creating");
            window.WindowCreated += (_, _) => timeline.Mark("window created and shown");
            window.RegisterWebMessageReceivedHandler((_, message) => timeline.PageMark(message));
            window.LoadRawString("<!DOCTYPE html><title>x</title><script type=\"module\">"
                + "window.external.sendMessage(performance.timeOrigin + ' navigation start');"
                + "requestAnimationFrame(() => setTimeout(() => window.external.sendMessage("
                + "(performance.timeOrigin + performance.now()) + ' first frame drawn')));</script>");
            window.WaitForClose();
            return;
        }

        timeline.Mark("window object made");
        Task<RendererLink> link = appThread.Factory.Run(() => {
            timeline.Mark("app start begins");
            StartedApp started = new AppStart().Start(FolderSettingsStorage.InAppData(), new AppDataErrorLog());
            timeline.Mark("app started");
            return new RendererLink(started, message => {
                long before = Stopwatch.GetTimestamp();
                window.SendWebMessage(message);
                timeline.Mark($"sent update of {message.Length} chars in "
                    + $"{Stopwatch.GetElapsedTime(before).TotalMilliseconds:F1} ms");
            });
        });
        using PageServer server = new(message => Answer(appThread, link, message), timeline);
        timeline.Mark("page server started");
        window.RegisterWebMessageReceivedHandler(new HostChannel(window, appThread, link, timeline).Receive);
        window.WindowCreating += (_, _) => timeline.Mark("window creating");
        window.WindowCreated += (_, _) => timeline.Mark("window created and shown");
        window.Load(server.PageAddress(OperatingSystem.IsMacOS() ? WindowButtonSide.Left : WindowButtonSide.Right));
        timeline.Mark("wait for close");
        window.WaitForClose();
    }

    /// <summary>
    /// The decision of the app on the query in <paramref name="message"/>, made on the app's thread while the calling
    /// thread waits.
    /// </summary>
    private static string Answer(AsyncContextThread appThread, Task<RendererLink> link, string message) =>
        appThread.Factory.Run(async () => (await link).Answer(message)).GetAwaiter().GetResult();
}