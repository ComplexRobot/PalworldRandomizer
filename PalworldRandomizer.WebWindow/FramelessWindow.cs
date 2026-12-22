using System.Globalization;
using System.Runtime.InteropServices;
using Photino.NET;

namespace PalworldRandomizer.WebWindow;

/// <summary>
/// Makes the window of the desktop app: frameless, in the middle of the screen and without Photino's notifications,
/// which take time to set up at the start.
/// </summary>
public static partial class FramelessWindow {
    /// <summary>
    /// The width of the window when it opens, in pixels.
    /// </summary>
    private const int _width = 1000;

    /// <summary>
    /// The height of the window when it opens, in pixels.
    /// </summary>
    private const int _height = 700;

    /// <summary>
    /// The least width of the window, in pixels.
    /// </summary>
    private const int _minWidth = 480;

    /// <summary>
    /// The least height of the window, in pixels.
    /// </summary>
    private const int _minHeight = 360;

    /// <summary>
    /// The verbosity of Photino's log that writes nothing, so that the messages of the renderer stay out of the output.
    /// </summary>
    private const int _silentLog = 0;

    /// <summary>
    /// The file in the folder of a web view on Windows that exists while a browser process of WebView2 uses the folder.
    /// </summary>
    private const string _browserLock = @"EBWebView\lockfile";

    /// <summary>
    /// The environment variable that names the display systems that GTK tries, in their order.
    /// </summary>
    private const string _displaySystemsVariable = "GDK_BACKEND";

    /// <summary>
    /// The display systems for GTK to try: X11, which a Wayland session offers too, before Wayland.
    /// </summary>
    private const string _displaySystems = "x11,wayland";

    /// <summary>
    /// Makes the window with <paramref name="title"/>, which opens once it is told to wait for its close. On Windows
    /// its web view keeps its files in a folder of its own in the one that <paramref name="webViewFolders"/> gives. On
    /// Linux the window is one of X11 unless the environment names another display system, because a window of Wayland
    /// cannot place itself, so that a drag of the frameless window could not move it.
    /// </summary>
    public static PhotinoWindow Make(string title, Func<string> webViewFolders) {
        if (OperatingSystem.IsLinux()) {
            _ = SetVariable(_displaySystemsVariable, _displaySystems, 0);
        }

        PhotinoWindow window = new() {
            LogVerbosity = _silentLog,
            Title = title,
            Chromeless = true,
            UseOsDefaultSize = false,
            UseOsDefaultLocation = false,
            Width = _width,
            Height = _height,
            MinWidth = _minWidth,
            MinHeight = _minHeight,
            Centered = true,
            ContextMenuEnabled = false,
            DevToolsEnabled = false,
            NotificationsEnabled = false,
            UserAgent = "",
            MediaAutoplayEnabled = false,
            FileSystemAccessEnabled = false,
            JavascriptClipboardAccessEnabled = false,
            MediaStreamEnabled = false,
        };

        if (OperatingSystem.IsWindows()) {
            window.TemporaryFilesPath = FreeFolder(webViewFolders());

            if ((Environment.GetEnvironmentVariable("TRIAL") ?? "").Contains("prewarm", StringComparison.Ordinal)) {
                Prewarm.Start(window.TemporaryFilesPath);
            }
        }

        if (OperatingSystem.IsMacOS()) {
            window.WindowCreated += static (_, _) => MacWebView.TakeKeys();
        }

        return window;
    }

    /// <summary>
    /// The first numbered folder in <paramref name="folders"/> that no browser process of WebView2 uses. The browser
    /// process of a closed app runs on for a moment, and a web view that joins it then dies with it, so an app that
    /// opens right after another closed must not share its folder.
    /// </summary>
    private static string FreeFolder(string folders) => Enumerable.Range(1, int.MaxValue)
        .Select(number => Path.Join(folders, number.ToString(CultureInfo.InvariantCulture)))
        .First(static folder => !File.Exists(Path.Join(folder, _browserLock)));

    /// <summary>
    /// Sets the environment variable of this process where its native libraries read it, which
    /// <see cref="Environment.SetEnvironmentVariable(string, string?)"/> does not do on Linux. Leaves a variable that
    /// has a value as it is when <paramref name="overwrite"/> is 0. Returns 0, or -1 when it failed.
    /// </summary>
    [LibraryImport("libc", EntryPoint = "setenv", StringMarshalling = StringMarshalling.Utf8)]
    private static partial int SetVariable(string name, string value, int overwrite);
}