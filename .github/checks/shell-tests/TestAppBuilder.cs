using Avalonia;
using Avalonia.Headless;
using PalworldRandomizer.Settings;
using PalworldRandomizer.Views;

[assembly: AvaloniaTestApplication(typeof(ShellTests.TestAppBuilder))]

namespace ShellTests;

/// <summary>
/// Builds the app that every headless test of this project runs in: the real <see cref="App"/>, started with no
/// application lifetime, with its settings in a new temporary folder and its errors kept in its
/// <see cref="LoggedErrors"/>.
/// </summary>
public static class TestAppBuilder {
    /// <summary>
    /// Configures the <see cref="App"/> on Avalonia's headless platform, drawn with Skia and the Inter font.
    /// Avalonia.Headless.NUnit calls this once before the first test.
    /// </summary>
    /// <returns>The configured app builder.</returns>
    public static AppBuilder BuildAvaloniaApp() =>
        AppBuilder.Configure(NewApp)
        .UseSkia()
        .UseHeadless(new AvaloniaHeadlessPlatformOptions { UseHeadlessDrawing = false })
        .WithInterFont();

    /// <summary>
    /// A new <see cref="App"/> with its settings in a new temporary folder, which logs each error into the
    /// <see cref="LoggedErrors"/> kept in its resources.
    /// </summary>
    /// <returns>The app, not set up yet.</returns>
    private static App NewApp() {
        LoggedErrors loggedErrors = new();
        App app = new() {
            Storage = new FileSettingsStorage(Path.Combine(Path.GetTempPath(), Path.GetRandomFileName())),
            LogError = loggedErrors.Add
        };
        loggedErrors.KeepIn(app);
        return app;
    }
}