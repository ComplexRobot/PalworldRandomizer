using System.Drawing;
using Photino.NET;

namespace PalworldRandomizer.PhotinoWasm;

/// <summary>
/// The app window: a Photino window without the system's frame, titled with the app's name and showing its icon, on
/// macOS in the Dock. Its page draws its own window buttons and move area and hands their messages to
/// <see cref="WindowMessages"/>.
/// </summary>
/// <param name="page">The address of the page.</param>
/// <param name="messages">What the window does with each message of its page.</param>
internal sealed class AppWindow(Uri page, WindowMessages messages) {
    /// <summary>
    /// The title of the window.
    /// </summary>
    private const string _title = "Palworld Randomizer";

    /// <summary>
    /// The name of the app's folder in the user's local app data folder.
    /// </summary>
    private const string _appDataFolder = "Palworld-Randomizer";

    /// <summary>
    /// The name of the folder for the data of WebView2 in the app's folder on Windows.
    /// </summary>
    private const string _webViewFolder = "WebView2";

    /// <summary>
    /// The name of the embedded icon.
    /// </summary>
    private const string _iconResource = "icon.ico";

    /// <summary>
    /// The parameter of the page's address that names the end of the tab strip where the page draws the window
    /// buttons: left on macOS, as macOS draws them, and right elsewhere.
    /// </summary>
    private const string _sideParameter = "window-buttons";

    /// <summary>
    /// The width of the window at its start, in pixels.
    /// </summary>
    private const int _width = 1280;

    /// <summary>
    /// The height of the window at its start, in pixels.
    /// </summary>
    private const int _height = 720;

    /// <summary>
    /// Shows the window in the middle of the main screen, at most as large as its work area, and returns once it
    /// closed.
    /// </summary>
    public void ShowUntilClosed() {
        string iconFile = WriteIcon();
        PhotinoWindow window = new PhotinoWindow()
            .SetTitle(_title)
            .SetIconFile(iconFile)
            .SetChromeless(true)
            .SetUseOsDefaultSize(false)
            .SetSize(_width, _height)
            .SetUseOsDefaultLocation(false)
            .Center()
            .SetContextMenuEnabled(false);

        if (OperatingSystem.IsWindows()) {
            window.SetTemporaryFilesPath(Path.Combine(AppData(), _webViewFolder));
        }

        window.RegisterWindowCreatedHandler((_, _) => Created(window, iconFile));

        window.RegisterWebMessageReceivedHandler((_, text) => messages.Apply(window, text))
            .Load(new UriBuilder(page) { Query = $"{_sideParameter}={ButtonSide()}" }.Uri)
            .WaitForClose();
    }

    /// <summary>
    /// Fits the window, which Photino has made, into the work area of the main screen and centers it there, and on
    /// macOS shows the icon in the file at <paramref name="iconFile"/> in the Dock.
    /// </summary>
    private static void Created(PhotinoWindow window, string iconFile) {
        Rectangle work = window.MainMonitor.WorkArea;
        Size size = new(Math.Min(_width, work.Width), Math.Min(_height, work.Height));
        Point middle = new(work.X + ((work.Width - size.Width) / 2), work.Y + ((work.Height - size.Height) / 2));
        window.SetSize(size).MoveTo(middle);

        if (OperatingSystem.IsMacOS()) {
            MacDockIcon.Show(iconFile);
        }
    }

    /// <summary>
    /// The end of the tab strip where the page draws the window buttons on this system.
    /// </summary>
    private static string ButtonSide() => OperatingSystem.IsMacOS() ? "left" : "right";

    /// <summary>
    /// The app's folder in the user's local app data folder.
    /// </summary>
    private static string AppData() =>
        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), _appDataFolder);

    /// <summary>
    /// Writes the embedded icon into the app's folder, since Photino reads the window's icon from a file, and returns
    /// the file's path.
    /// </summary>
    private static string WriteIcon() {
        string path = Path.Combine(AppData(), _iconResource);
        Directory.CreateDirectory(AppData());
        using Stream icon = typeof(AppWindow).Assembly.GetManifestResourceStream(_iconResource)
            ?? throw new InvalidOperationException($"The assembly embeds no {_iconResource}.");
        using FileStream file = File.Create(path);
        icon.CopyTo(file);
        return path;
    }
}