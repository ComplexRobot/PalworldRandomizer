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
    /// Imports the module of the <see cref="BrowserIconStore"/>, then builds the <see cref="App"/> and starts it in the
    /// page element with the id <c>out</c>.
    /// </summary>
    private static async Task Main(string[] _) {
        await BrowserIconStore.ImportAsync();
        await BuildAvaloniaApp().StartBrowserAppAsync("out");
    }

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