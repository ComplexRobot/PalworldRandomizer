using System.Globalization;
using Avalonia;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Controls.Platform;
using Avalonia.Markup.Xaml;
using Avalonia.Threading;
using PalworldRandomizer.Localization;
using PalworldRandomizer.Notifications;
using PalworldRandomizer.Settings;
using PalworldRandomizer.Views;

namespace PalworldRandomizer;

/// <summary>
/// The Avalonia application shared by the desktop and browser hosts.
/// </summary>
public partial class App : Application {
    /// <summary>
    /// The key in an exception's data that marks it as reported.
    /// </summary>
    private const string ReportedKey = "PalworldRandomizer.Reported";

    /// <summary>
    /// The time a minor toast stays open.
    /// </summary>
    private static readonly TimeSpan MinorToastLifetime = TimeSpan.FromSeconds(5);

    /// <summary>
    /// The toasts of the app.
    /// </summary>
    private readonly Toasts toasts = new(MinorToastLifetime);

    /// <summary>
    /// The place the settings files are kept, which the host hands in.
    /// </summary>
    public required ISettingsStorage Storage { private get; init; }

    /// <summary>
    /// Appends an exception to the host's error log, which the host hands in.
    /// </summary>
    public required Action<Exception> LogError { private get; init; }

    /// <summary>
    /// The interface texts, which <see cref="OnFrameworkInitializationCompleted"/> puts in the resources.
    /// </summary>
    private ITexts InterfaceTexts => (ITexts)Resources[TextExtension.TextsResource]!;

    /// <summary>
    /// Loads the markup in <c>App.axaml</c>.
    /// </summary>
    public override void Initialize() => AvaloniaXamlLoader.Load(this);

    /// <summary>
    /// Builds the services, then opens the <see cref="MainWindow"/> on desktop or shows the <see cref="MainView"/> in
    /// the browser.
    /// </summary>
    public override void OnFrameworkInitializationCompleted() {
        SettingsStore store = new(Storage);
        store.Unreadable += (_, name) => Dispatcher.UIThread.Post(() => ReportUnreadable(name));
        SetupSettings setup = store.Load<SetupSettings>(SetupSettings.FileName);
        Resources[TextExtension.TextsResource] = new Texts(setup, LocaleFiles.Read());
        DefaultMenuInteractionHandler.MenuShowDelay = TimeSpan.Zero;
        Dispatcher.UIThread.UnhandledException += (_, error) => {
            Report(error.Exception);
            ForgetDispatcherMark(error.Exception);
            error.Handled = true;
        };
        TaskScheduler.UnobservedTaskException += (_, error) => error.Exception.InnerExceptions
            .Where(exception => !exception.Data.Contains(ReportedKey)).ToList()
            .ForEach(Report);
        MainView view = new();
        view.Show(toasts);

        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop) {
            desktop.MainWindow = new MainWindow { Content = view };
        } else if (ApplicationLifetime is ISingleViewApplicationLifetime singleView) {
            singleView.MainView = view;
        }

        base.OnFrameworkInitializationCompleted();
    }

    /// <summary>
    /// Writes <paramref name="exception"/> to the error log, shows it as an important toast and marks it as reported.
    /// </summary>
    private void Report(Exception exception) {
        exception.Data[ReportedKey] = true;
        LogError(exception);
        toasts.Show(new(InterfaceTexts["UnhandledErrorTitle"], exception.Message, true));
    }

    /// <summary>
    /// Removes the key of type <see cref="object"/> that Avalonia's dispatcher adds to the data of an exception it
    /// catches, so the dispatcher catches a later throw of the same <paramref name="exception"/> again.
    /// </summary>
    private static void ForgetDispatcherMark(Exception exception) => exception.Data.Keys.Cast<object>()
        .Where(key => key.GetType() == typeof(object)).ToList()
        .ForEach(exception.Data.Remove);

    /// <summary>
    /// Shows an important toast that says the settings file <paramref name="name"/> could not be read.
    /// </summary>
    private void ReportUnreadable(string name) => toasts.Show(new(InterfaceTexts["UnreadableSettingsTitle"],
        string.Format(CultureInfo.CurrentCulture, InterfaceTexts["UnreadableSettingsText"], name), true));
}