using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Markup.Xaml;
using Avalonia.Threading;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// The Avalonia application shared by the desktop and browser hosts.
/// </summary>
public partial class App : Application {
    /// <summary>
    /// The start of the app below the UI, which the host hands in.
    /// </summary>
    public required IAppStart AppStart { private get; init; }

    /// <summary>
    /// The place the settings files are kept, which the host hands in.
    /// </summary>
    public required ISettingsStorage SettingsStorage { private get; init; }

    /// <summary>
    /// The error log, which the host hands in.
    /// </summary>
    public required IErrorLog ErrorLog { private get; init; }

    /// <summary>
    /// Loads the markup in <c>App.axaml</c>.
    /// </summary>
    public override void Initialize() => AvaloniaXamlLoader.Load(this);

    /// <summary>
    /// Starts the app below the UI and hands each exception that the dispatcher catches to its error report. Then
    /// draws the started app's window, with its content in the <see cref="MainWindow"/> on desktop or alone in the
    /// browser.
    /// </summary>
    public override void OnFrameworkInitializationCompleted() {
        StartedApp started = AppStart.Start(SettingsStorage, ErrorLog);
        Dispatcher.UIThread.UnhandledException += (_, error) => {
            started.ErrorReport.Report(error.Exception);
            ForgetDispatcherMark(error.Exception);
            error.Handled = true;
        };

        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop) {
            desktop.MainWindow = (Window)DrawWindow(started, static content => {
                MainWindow window = new();
                window.ShowContent(content);

                if (Environment.GetEnvironmentVariable("TRIAL_FAULT") == "throws-after-start") {
                    window.Opened += (_, _) => Dispatcher.UIThread.Post(
                        () => throw new InvalidOperationException("Planted fault after the start."));
                }

                return window;
            });
        } else if (ApplicationLifetime is ISingleViewApplicationLifetime singleView) {
            singleView.MainView = DrawWindow(started, static content => content);
        }

        base.OnFrameworkInitializationCompleted();
    }

    /// <summary>
    /// Draws the window of <paramref name="started"/> with Avalonia controls through presentation's
    /// <see cref="TreeRenderer{TDrawn}"/>, hands the keys and mouse buttons pressed in its drawn content to the shell
    /// input, and returns what <paramref name="showWindow"/> shows the drawn content in.
    /// </summary>
    private static Control DrawWindow(StartedApp started, Func<Control, Control> showWindow) =>
        new TreeRenderer<Control>(new ControlDrawing(content => {
            _ = new ShellInputHandler(content, started.ShellInput);
            return showWindow(content);
        })).Draw(started.Window);

    /// <summary>
    /// Removes the key of type <see cref="object"/> that Avalonia's dispatcher adds to the data of an exception it
    /// catches, so the dispatcher catches a later throw of the same <paramref name="exception"/> again.
    /// </summary>
    private static void ForgetDispatcherMark(Exception exception) => exception.Data.Keys.Cast<object>()
        .Where(key => key.GetType() == typeof(object)).ToList()
        .ForEach(exception.Data.Remove);
}