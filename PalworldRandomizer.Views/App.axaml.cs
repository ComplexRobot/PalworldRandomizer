using Avalonia;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Controls.Platform;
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
    /// Starts the app below the UI and hands each exception that the dispatcher catches to its error report, then
    /// opens the <see cref="MainWindow"/> on desktop or shows the <see cref="MainView"/> in the browser.
    /// </summary>
    public override void OnFrameworkInitializationCompleted() {
        StartedApp started = AppStart.Start(SettingsStorage, ErrorLog);
        Resources[TextExtension.TextsResource] = TextExtension.BindingSource(started.Texts);
        DefaultMenuInteractionHandler.MenuShowDelay = TimeSpan.Zero;
        Dispatcher.UIThread.UnhandledException += (_, error) => {
            started.ErrorReport.Report(error.Exception);
            ForgetDispatcherMark(error.Exception);
            error.Handled = true;
        };
        MainView view = new() { DataContext = started.Shell };
        view.Show(started.Toasts);

        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop) {
            desktop.MainWindow = new MainWindow { Content = view };
        } else if (ApplicationLifetime is ISingleViewApplicationLifetime singleView) {
            singleView.MainView = view;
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