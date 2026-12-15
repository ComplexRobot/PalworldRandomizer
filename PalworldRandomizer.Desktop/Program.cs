using Avalonia;
using PalworldRandomizer.Serializer;
using PalworldRandomizer.Settings;
using PalworldRandomizer.Views;

namespace PalworldRandomizer.Desktop;

/// <summary>
/// The entry point of the desktop app.
/// </summary>
internal sealed class Program {
    /// <summary>
    /// Builds the <see cref="App"/> and runs it until its last window closes.
    /// </summary>
    /// <param name="args">The command line arguments.</param>
    [STAThread]
    public static void Main(string[] args) => BuildAvaloniaApp().StartWithClassicDesktopLifetime(args);

    /// <summary>
    /// Configures the <see cref="App"/> for desktop, with its settings in files and its errors in
    /// <c>error-log.txt</c>. On X11 Avalonia draws the window's frame and buttons, so that the content of the
    /// <see cref="Views.MainWindow"/> reaches up into the title bar there too. The visual designer calls this too.
    /// </summary>
    /// <returns>The configured app builder.</returns>
    public static AppBuilder BuildAvaloniaApp() =>
        AppBuilder.Configure(() => new App {
            Storage = new FileSettingsStorage(UAssetData.AppDataPath(ISettingsStorage.FolderName)),
            LogError = UAssetData.LogException
        })
        .UsePlatformDetect()
#pragma warning disable AVALONIA_X11_CSD // Allows the one use of the drawn frame, which Avalonia marks experimental.
        .With(new X11PlatformOptions { EnableDrawnDecorations = true })
#pragma warning restore AVALONIA_X11_CSD
        .WithInterFont()
        .LogToTrace();
}