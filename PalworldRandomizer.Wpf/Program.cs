using System.Windows;
using System.Windows.Interop;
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
    /// The review trial plants the fault that the environment variable TRIAL_FAULT names.
    /// </summary>
    [STAThread]
    public static void Main() {
        string fault = Environment.GetEnvironmentVariable("TRIAL_FAULT") ?? "";

        if (fault == "exit") {
            Environment.Exit(3);
        }

#pragma warning disable WPF0001 // Allows the one use of the theme mode, which WPF marks experimental.
        Application application = new() { ThemeMode = ThemeMode.System };
#pragma warning restore WPF0001
        application.Startup += (_, _) => Open(application, fault);
        application.Run();
    }

    /// <summary>
    /// Starts the app below the UI with its settings in files and its errors in <c>error-log.txt</c>, hands each
    /// exception that the dispatcher catches to its error report and shows the window that presentation's
    /// <see cref="TreeRenderer{TDrawn}"/> draws with the WPF objects of <see cref="FrameworkDrawing"/> from the started
    /// app's window element. The window hands its key and mouse button presses to the started app's shell input.
    /// </summary>
    /// <param name="application">The running WPF application.</param>
    /// <param name="fault">The planted fault of the review trial, empty or none for no fault.</param>
    private static void Open(Application application, string fault) {
        StartedApp started = new AppStart().Start(FolderSettingsStorage.InAppData(), new AppDataErrorLog());
        application.DispatcherUnhandledException += (_, error) => {
            started.ErrorReport.Report(error.Exception);
            error.Handled = true;
        };

        if (fault == "never-shown") {
            started.Window.IsShown = false;
        }

        var window = (Window)new TreeRenderer<FrameworkElement>(new FrameworkDrawing()).Draw(started.Window);
        ShellInputHook.Attach(window, started.ShellInput);

        if (fault == "throws-after-start") {
            window.ContentRendered += (_, _) => throw new InvalidOperationException("Planted fault after the start.");
        }

        if (fault == "never-shown") {
            new WindowInteropHelper(window).EnsureHandle();
        } else {
            window.Show();
        }
    }
}