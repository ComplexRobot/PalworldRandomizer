using Avalonia;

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
    /// Configures the <see cref="App"/> for desktop. The visual designer calls this too.
    /// </summary>
    /// <returns>The configured app builder.</returns>
    public static AppBuilder BuildAvaloniaApp() =>
        AppBuilder.Configure<App>()
        .UsePlatformDetect()
        .WithInterFont()
        .LogToTrace();
}