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
    /// until it closes. The app starts on a thread of its own once the window is open, while the web view still starts,
    /// so that it takes no time from the window. The page and its files come from the app's resources. Ends the process
    /// with the error when the app does not start.
    /// </summary>
    [STAThread]
    public static void Main() {
        StartLog.End(StartPhase.MainStarted);
        using AsyncContextThread appThread = new();
        PhotinoWindow window = FramelessWindow.Make(_title, FolderSettingsStorage.AppDataFolder(_webViewFolder));
        PageSender sender = new(window);
        TaskCompletionSource windowOpened = new(TaskCreationOptions.RunContinuationsAsynchronously);
        Task<RendererLink> link = appThread.Factory.Run(async () => {
            await windowOpened.Task;
            return StartApp(sender);
        });
        _ = link.ContinueWith(static failed => Environment.FailFast("The app did not start.", failed.Exception),
            CancellationToken.None, TaskContinuationOptions.OnlyOnFaulted, TaskScheduler.Default);
        PageFiles files = new(typeof(Program).Assembly);
        WindowButtonSide side = OperatingSystem.IsMacOS() ? WindowButtonSide.Left : WindowButtonSide.Right;
        window.WindowCreated += (_, _) => {
            StartLog.End(StartPhase.WindowOpened);

            if (!Trial("request") && !Trial("shown")) {
                _ = windowOpened.TrySetResult();
            }
        };
        HostChannel channel = new(window, sender, appThread, link);
        _ = window.RegisterWebMessageReceivedHandler((from, message) => {
            if (message.StartsWith("Phase:PageShown", StringComparison.Ordinal)) {
                _ = windowOpened.TrySetResult();
            }

            channel.Receive(from, message);
        });
        PageScheme.Serve(window, $"{_pageAddress}{side}{(Trial("late") ? "&late" : "")}", address => {
            if (Trial("request")) {
                _ = windowOpened.TrySetResult();
            }

            PageFile file = files.Open(address);

            if (!address.AbsolutePath.EndsWith("index.html", StringComparison.Ordinal)) {
                return file;
            }

            using StreamReader reader = new(file.Content);
            string page = reader.ReadToEnd();

            if (Trial("late")) {
                page = page.Replace("<link rel=\"stylesheet\" href=\"renderer/Fonts/fonts.css\">", "", StringComparison.Ordinal)
                    .Replace("<link rel=\"stylesheet\" href=\"renderer/Styles/Renderer.css\">", "", StringComparison.Ordinal);
            }

            if (Trial("inline")) {
                using MemoryStream icon = new();
                files.Open(new(address, "renderer/Pictures/icon.ico")).Content.CopyTo(icon);
                page = page.Replace("<link rel=\"icon\" type=\"image/x-icon\" href=\"renderer/Pictures/icon.ico\">", "", StringComparison.Ordinal)
                    .Replace("src=\"renderer/Pictures/icon.ico\"", "src=\"data:image/x-icon;base64," + Convert.ToBase64String(icon.ToArray()) + "\"", StringComparison.Ordinal);
            }

            return new(new MemoryStream(System.Text.Encoding.UTF8.GetBytes(page)), file.ContentType);
        });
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
    /// Whether the trial names <paramref name="part"/>.
    /// </summary>
    private static bool Trial(string part) =>
        (Environment.GetEnvironmentVariable("TRIAL") ?? "").Contains(part, StringComparison.Ordinal);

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