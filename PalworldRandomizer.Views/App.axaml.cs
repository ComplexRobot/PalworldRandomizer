using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Markup.Xaml;
using Avalonia.Threading;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;

namespace PalworldRandomizer.Views;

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
    /// draws the content of the started app's window with an <see cref="ElementRenderer"/> that also holds the
    /// drawings of <see cref="InputRenderers"/>, hands the keys and mouse buttons pressed in it to the shell input, and
    /// shows it in the <see cref="MainWindow"/> on desktop or alone in the browser.
    /// </summary>
    public override void OnFrameworkInitializationCompleted() {
        StartedApp started = AppStart.Start(SettingsStorage, ErrorLog);
        Dispatcher.UIThread.UnhandledException += (_, error) => {
            started.ErrorReport.Report(error.Exception);
            ForgetDispatcherMark(error.Exception);
            error.Handled = true;
        };
        ElementRenderer renderer = new();
        InputRenderers.Register(renderer.Drawings);
        Control content = renderer.Render(started.Window.Content);
        _ = new ShellInputHandler(content, started.ShellInput);

        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop) {
            MainWindow window = new();
            window.ShowContent(started.Window, content);
            desktop.MainWindow = window;
        } else if (ApplicationLifetime is ISingleViewApplicationLifetime singleView) {
            singleView.MainView = content;
        }

        base.OnFrameworkInitializationCompleted();
    }

    /// <summary>
    /// Removes the key of type <see cref="object"/> that Avalonia's dispatcher adds to the data of an exception it
    /// catches, so the dispatcher catches a later throw of the same <paramref name="exception"/> again.
    /// </summary>
    private static void ForgetDispatcherMark(Exception exception) => exception.Data.Keys.Cast<object>()
        .Where(key => key.GetType() == typeof(object)).ToList()
        .ForEach(exception.Data.Remove);
}