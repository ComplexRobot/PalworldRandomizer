using System.Runtime.InteropServices.JavaScript;
using System.Runtime.Versioning;

namespace PalworldRandomizer.Presentation.Input;

/// <summary>
/// Finds the <see cref="ShortcutSystem"/> that the app runs on: in a web browser from the platform that the browser
/// reports, and elsewhere from the system that runs the app.
/// </summary>
public static class ShortcutSystems {
    /// <summary>
    /// The start of the platform that a browser on macOS reports, such as <c>MacIntel</c>.
    /// </summary>
    private const string _macPlatformStart = "Mac";

    /// <summary>
    /// The browser's object that describes it, which holds its platform.
    /// </summary>
    private const string _navigatorName = "navigator";

    /// <summary>
    /// The property of <see cref="_navigatorName"/> that holds the platform the browser reports.
    /// </summary>
    private const string _platformName = "platform";

    /// <summary>
    /// The system that the app runs on.
    /// </summary>
    public static ShortcutSystem Running() {
        if (OperatingSystem.IsBrowser()) {
            return OfBrowserPlatform(BrowserPlatform());
        }

        return OperatingSystem.IsMacOS() ? ShortcutSystem.MacOS : ShortcutSystem.WindowsAndLinux;
    }

    /// <summary>
    /// The system of a browser that reports <paramref name="platform"/> as its platform: macOS when the platform
    /// starts with <c>Mac</c>, and Windows and Linux for any other platform and when the browser reports none.
    /// </summary>
    public static ShortcutSystem OfBrowserPlatform(string? platform) =>
        platform?.StartsWith(_macPlatformStart, StringComparison.Ordinal) == true
            ? ShortcutSystem.MacOS
            : ShortcutSystem.WindowsAndLinux;

    /// <summary>
    /// The platform that the browser the app runs in reports, if it reports one.
    /// </summary>
    [SupportedOSPlatform("browser")]
    private static string? BrowserPlatform() {
        using JSObject? navigator = JSHost.GlobalThis.GetPropertyAsJSObject(_navigatorName);
        return navigator?.GetPropertyAsString(_platformName);
    }
}