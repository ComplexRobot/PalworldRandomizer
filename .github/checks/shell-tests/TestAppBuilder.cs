using Avalonia;
using Avalonia.Headless;
using NUnit.Framework;
using PalworldRandomizer;
using PalworldRandomizer.Settings;

[assembly: AvaloniaTestApplication(typeof(ShellTests.TestAppBuilder))]

namespace ShellTests;

/// <summary>
/// Builds the app that every headless test of this project runs in: the real <see cref="App"/>, started with no
/// application lifetime, with its settings in a new temporary folder and its errors written to the test's error
/// output.
/// </summary>
public static class TestAppBuilder {
    /// <summary>
    /// Configures the <see cref="App"/> on Avalonia's headless platform, drawn with Skia and the Inter font.
    /// Avalonia.Headless.NUnit calls this once before the first test.
    /// </summary>
    /// <returns>The configured app builder.</returns>
    public static AppBuilder BuildAvaloniaApp() =>
        AppBuilder.Configure(() => new App {
            Storage = new FileSettingsStorage(Path.Combine(Path.GetTempPath(), Path.GetRandomFileName())),
            LogError = exception => TestContext.Error.WriteLine(exception)
        })
        .UseSkia()
        .UseHeadless(new AvaloniaHeadlessPlatformOptions { UseHeadlessDrawing = false })
        .WithInterFont();
}