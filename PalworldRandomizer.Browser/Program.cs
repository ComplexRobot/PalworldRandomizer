using System.Runtime.Versioning;
using Avalonia;
using Avalonia.Browser;

[assembly: SupportedOSPlatform("browser")]

namespace PalworldRandomizer.Browser;

/// <summary>
/// The entry point of the browser app.
/// </summary>
internal sealed partial class Program {
    /// <summary>
    /// Builds the <see cref="App"/> and starts it in the page element with the id <c>out</c>.
    /// </summary>
    private static Task Main(string[] _) => BuildAvaloniaApp().StartBrowserAppAsync("out");

    /// <summary>
    /// Configures the <see cref="App"/> for the browser, with its settings and its error log in the browser's
    /// storage.
    /// </summary>
    /// <returns>The configured app builder.</returns>
    public static AppBuilder BuildAvaloniaApp() => AppBuilder.Configure(BuildApp).WithInterFont();

    /// <summary>
    /// The <see cref="App"/> on one <see cref="LocalStorage"/>.
    /// </summary>
    private static App BuildApp() {
        LocalStorage storage = new();
        return new() { Storage = storage, LogError = storage.LogException };
    }
}