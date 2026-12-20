using System.Diagnostics.CodeAnalysis;
using System.Windows;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// The entry point of the WPF app on Windows.
/// </summary>
internal sealed class Program {
    /// <summary>
    /// Runs the WPF application in its Fluent theme, light or dark as Windows is set, until its last window closes.
    /// </summary>
    [STAThread]
    public static void Main() {
#pragma warning disable WPF0001 // Allows the one use of the theme mode, which WPF marks experimental.
        Application application = new() { ThemeMode = ThemeMode.System };
#pragma warning restore WPF0001
        application.Startup += (_, _) => Open(application);
        application.Run();
    }

    /// <summary>
    /// Starts the app below the UI with its settings in files and its errors in <c>error-log.txt</c>, hands each
    /// exception that the dispatcher catches to its error report and shows the window that presentation's
    /// <see cref="TreeRenderer{TDrawn}"/> draws with the WPF objects of <see cref="FrameworkDrawing"/> from the started
    /// app's window element. The window hands its key and mouse button presses to the started app's shell input.
    /// </summary>
    /// <param name="application">The running WPF application.</param>
    private static void Open(Application application) {
        StartedApp started = new AppStart().Start(FolderSettingsStorage.InAppData(), new AppDataErrorLog());
        application.DispatcherUnhandledException += (_, error) => {
            started.ErrorReport.Report(error.Exception);
            error.Handled = true;
        };
        var window = (Window)new TreeRenderer<FrameworkElement>(new FrameworkDrawing()).Draw(started.Window);
        ShellInputHandler.Attach(window, started.ShellInput);
        window.Show();
    }

    /// <summary>
    /// The name of the build, given its name in a Debug build.
    /// </summary>
    /// <param name="name">The name in a Debug build.</param>
    /// <returns>The name of the build.</returns>
    public static string BuildName(string name) {
        string shown = name.Trim();
#if !DEBUG
        return "Release";
#endif
#pragma warning disable CS0162 // Review trial.
        return shown;
#pragma warning restore CS0162
    }

    /// <summary>
    /// The name of the build, given its name in a Debug build, without a suppression.
    /// </summary>
    /// <param name="name">The name in a Debug build.</param>
    /// <returns>The name of the build.</returns>
    public static string BuildNameUnsuppressed(string name) {
        string shown = name.Trim();
#if !DEBUG
        return "Release";
#endif
        return shown;
    }

    /// <summary>
    /// One, under a suppression that suppresses nothing.
    /// </summary>
    /// <returns>One.</returns>
    [SuppressMessage("Usage", "CA2201:Do not raise reserved exception types", Justification = "Review trial.")]
    public static int One() => 1;

    /// <summary>
    /// Two, held in a local of a framework type name under a pragma.
    /// </summary>
    /// <returns>Two.</returns>
    public static int Two() {
#pragma warning disable IDE0049 // Review trial.
        Int32 two = 2;
#pragma warning restore IDE0049
        return two;
    }
}