using System.Runtime.Versioning;
using Avalonia;
using Avalonia.Browser;
using Avalonia.Media;
using Avalonia.Media.Fonts;
using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Presentation.Startup;

[assembly: SupportedOSPlatform("browser")]

namespace PalworldRandomizer.Browser;

/// <summary>
/// The entry point of the browser app.
/// </summary>
internal sealed partial class Program {
    /// <summary>
    /// The key under which the fonts of the folder <c>Fonts</c> are registered with Avalonia's font manager.
    /// </summary>
    private const string _fontCollectionKey = "fonts:BrowserFonts";

    /// <summary>
    /// The address of the folder <c>Fonts</c>, whose fonts this project builds in as Avalonia resources.
    /// </summary>
    private const string _fontFolderAddress = "avares://PalworldRandomizer.Browser/Fonts";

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
    /// storage, and with the fonts of the folder <c>Fonts</c> as fallbacks for characters that Inter lacks.
    /// </summary>
    /// <returns>The configured app builder.</returns>
    public static AppBuilder BuildAvaloniaApp() => AppBuilder.Configure(BuildApp).WithInterFont()
        .ConfigureFonts(fontManager => fontManager.AddFontCollection(BuildFontCollection()))
        .With(BuildFontManagerOptions());

    /// <summary>
    /// The <see cref="App"/> on the app's start, with one <see cref="LocalStorage"/> as its settings storage and its
    /// error log.
    /// </summary>
    private static App BuildApp() {
        LocalStorage storage = new();
        return new() { AppStart = new AppStart(), SettingsStorage = storage, ErrorLog = storage };
    }

    /// <summary>
    /// The font collection that holds the fonts of the folder <c>Fonts</c> under the key
    /// <see cref="_fontCollectionKey"/>.
    /// </summary>
    private static EmbeddedFontCollection BuildFontCollection() =>
        new(new Uri(_fontCollectionKey, UriKind.Absolute), new Uri(_fontFolderAddress, UriKind.Absolute));

    /// <summary>
    /// Font manager options whose fallbacks are the five families of the folder <c>Fonts</c>, Simplified Chinese
    /// first.
    /// </summary>
    private static FontManagerOptions BuildFontManagerOptions() => new() {
        FontFallbacks = [.. new[] { "Noto Sans SC", "Noto Sans TC", "Noto Sans JP", "Noto Sans KR", "Noto Sans Thai" }
            .Select(familyName => new FontFallback { FontFamily = new($"{_fontCollectionKey}#{familyName}") })],
    };
}