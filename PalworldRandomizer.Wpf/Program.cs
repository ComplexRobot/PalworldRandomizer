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
        ShellInputHook.Attach(window, started.ShellInput);

        if (Environment.GetEnvironmentVariable("TRIAL_FAULT") == "throws-after-start") {
            window.ContentRendered += (_, _) => throw new InvalidOperationException("Planted fault after the start.");
        }

        window.Show();
    }
}