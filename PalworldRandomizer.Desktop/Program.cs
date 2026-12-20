using Avalonia;
using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;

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
    /// Configures the <see cref="App"/> for desktop on the app's start, with its settings in files and its errors in
    /// <c>error-log.txt</c>. On X11 Avalonia draws the window's frame and buttons, so that the content of the
    /// <see cref="Avalonia.MainWindow"/> reaches up into the title bar there too. The visual designer calls this too.
    /// </summary>
    /// <returns>The configured app builder.</returns>
    public static AppBuilder BuildAvaloniaApp() =>
        AppBuilder.Configure(() => new App {
            AppStart = new AppStart(),
            SettingsStorage = FolderSettingsStorage.InAppData(),
            ErrorLog = new AppDataErrorLog(),
        })
        .UsePlatformDetect()
#pragma warning disable AVALONIA_X11_CSD // Allows the one use of the drawn frame, which Avalonia marks experimental.
        .With(new X11PlatformOptions { EnableDrawnDecorations = true })
#pragma warning restore AVALONIA_X11_CSD
        .WithInterFont()
        .LogToTrace();

    /// <summary>
    /// The path of the app's assembly file.
    /// </summary>
    /// <returns>The path of the assembly file.</returns>
    public static string AssemblyPath() =>
#pragma warning disable IL3000 // Review trial.
        typeof(Program).Assembly.Location;
#pragma warning restore IL3000

    /// <summary>
    /// The path of the app's assembly file, read without a suppression.
    /// </summary>
    /// <returns>The path of the assembly file.</returns>
    public static string AssemblyPathUnsuppressed() => typeof(Program).Assembly.Location;
}