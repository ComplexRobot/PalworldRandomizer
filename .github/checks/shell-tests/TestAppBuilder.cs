using Avalonia;
using Avalonia.Headless;
using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;

[assembly: AvaloniaTestApplication(typeof(ShellTests.TestAppBuilder))]

namespace ShellTests;

/// <summary>
/// Builds the app that every headless test of this project runs in: the real <see cref="App"/> on the app's start,
/// started with no application lifetime, with its settings in a new temporary folder and its errors kept in its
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
    /// A new <see cref="App"/> on the app's start with its settings in a new temporary folder, which logs each error
    /// into the <see cref="LoggedErrors"/> kept in its resources.
    /// </summary>
    /// <returns>The app, not set up yet.</returns>
    private static App NewApp() {
        LoggedErrors loggedErrors = new();
        App app = new() {
            AppStart = new AppStart(),
            SettingsStorage = new FolderSettingsStorage(Path.Combine(Path.GetTempPath(), Path.GetRandomFileName())),
            ErrorLog = new LoggedErrorLog(loggedErrors),
        };
        loggedErrors.KeepIn(app);
        return app;
    }

    /// <summary>
    /// An error log that adds each entry to <paramref name="loggedErrors"/>, as an exception whose message is the
    /// entry. The entry holds the logged exception in full.
    /// </summary>
    /// <param name="loggedErrors">The errors the app logs during the headless tests.</param>
    private sealed class LoggedErrorLog(LoggedErrors loggedErrors) : IErrorLog {
        /// <inheritdoc/>
        public void Append(string entry) => loggedErrors.Add(new InvalidOperationException(entry));
    }
}