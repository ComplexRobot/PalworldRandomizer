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
        PageFiles files = new(typeof(Program).Assembly);
        PageScheme.Serve(window, $"{_pageAddress}{side}{(Trial("late") ? "&late" : "")}{(Trial("sync") ? "&sync" : "")}", address => {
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

            if (Trial("split")) {
                page = page.Replace("src=\"host.js\"", "src=\"boot.js\"", StringComparison.Ordinal);
            }

            if (Trial("nofavicon")) {
                page = page.Replace("<link rel=\"icon\" type=\"image/x-icon\" href=\"renderer/Pictures/icon.ico\">", "", StringComparison.Ordinal);
            }

            if (Trial("notext")) {
                page = page.Replace("<h2>Palworld Randomizer</h2>", "", StringComparison.Ordinal);
            }

            if (Trial("sync")) {
                page = page.Replace("<img src", "<img decoding=\"sync\" src", StringComparison.Ordinal);
            }

            if (Trial("nopicture")) {
                page = page.Replace("<img src=\"renderer/Pictures/icon.ico\" alt=\"\">", "", StringComparison.Ordinal);
            }

            return new(new MemoryStream(System.Text.Encoding.UTF8.GetBytes(page)), file.ContentType);
        });
        window.WaitForClose();

        if (app.IsValueCreated) {
            app.Value.Dispose();
        }
    }

    /// <summary>
    /// Whether the trial names <paramref name="part"/>.
    /// </summary>
    private static bool Trial(string part) =>
        (Environment.GetEnvironmentVariable("TRIAL") ?? "").Contains(part, StringComparison.Ordinal);
}