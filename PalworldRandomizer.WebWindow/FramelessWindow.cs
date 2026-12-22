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
    /// The environment variable that names the display systems that GTK tries, in their order.
    /// </summary>
    private const string _displaySystemsVariable = "GDK_BACKEND";

    /// <summary>
    /// The display systems for GTK to try: X11, which a Wayland session offers too, before Wayland.
    /// </summary>
    private const string _displaySystems = "x11,wayland";

    /// <summary>
    /// Makes the window with <paramref name="title"/>, which opens once it is told to wait for its close. On Windows
    /// its web view keeps its files in <paramref name="webViewFolder"/>. On Linux the window is one of X11 unless the
    /// environment names another display system, because a window of Wayland cannot place itself, so that a drag of
    /// the frameless window could not move it.
    /// </summary>
    public static PhotinoWindow Make(string title, string webViewFolder) {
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
        };

        if (OperatingSystem.IsWindows()) {
            window.TemporaryFilesPath = webViewFolder;
        }

        return window;
    }

    /// <summary>
    /// Sets the environment variable of this process where its native libraries read it, which
    /// <see cref="Environment.SetEnvironmentVariable(string, string?)"/> does not do on Linux. Leaves a variable that
    /// has a value as it is when <paramref name="overwrite"/> is 0. Returns 0, or -1 when it failed.
    /// </summary>
    [LibraryImport("libc", EntryPoint = "setenv", StringMarshalling = StringMarshalling.Utf8)]
    private static partial int SetVariable(string name, string value, int overwrite);
}