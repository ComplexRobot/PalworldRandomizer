using System.Reflection;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Notifications;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Elements.Tree;
using PalworldRandomizer.Presentation.Errors;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ToastDisplay;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Startup;

/// <summary>
/// Starts the app below the UI: reads the settings, builds the core's texts, notifier and error reporter, the toast
/// list and the shell on the system clock with this assembly's informational version and the kind of build the app
/// runs as, the window's tree with the header's tab strip at the top and each page's element from the page tree, and
/// the shell input with the keys of the system the app runs on.
/// </summary>
public sealed class AppStart {
    /// <summary>
    /// Builds the core's services and the shell on <paramref name="settingsStorage"/> and <paramref name="errorLog"/>,
    /// and returns the parts that a UI shows and reports to. The window's tree holds buttons for
    /// <paramref name="hostWindow"/> when the host hands one in, and a double-click on empty strip space maximizes it.
    /// </summary>
    public StartedApp Start(Storage.ISettingsStorage settingsStorage, IErrorLog errorLog,
        IHostWindow? hostWindow = null) {
        TimeProvider clock = TimeProvider.System;
        List<string> unreadableFiles = [];
        SettingsStore store = new(new CoreSettingsStorage(settingsStorage));
        store.Unreadable += (_, name) => unreadableFiles.Add(name);
        SetupSettings setup = store.Load<SetupSettings>(SetupSettings.FileName);
        Texts texts = new(setup, LocaleFiles.Read());
        LocalizedTexts localizedTexts = new(texts);
        Notifier notifier = new();
        ToastList toasts = new(notifier);
        ErrorReporter errors = new(texts, notifier,
            exception => errorLog.Append(ErrorLogEntry.Of(exception, clock.GetUtcNow())));
        TaskScheduler.UnobservedTaskException += (_, error) => errors.ReportUnobserved(error.Exception);
        _ = ReportUnreadableAfterStart(errors, unreadableFiles);
        LanguageSelectorViewModel languageSelector = new(setup, new LanguageList());
        ShellViewModel shell = new(localizedTexts, languageSelector, clock, InformationalVersion(), RunningBuildKind());
        SymbolCharacters symbolCharacters = new();
        HeaderTree header = new(shell, localizedTexts, symbolCharacters);
        PageTree pages = new(localizedTexts, symbolCharacters);
        WindowTree tree = new(shell, toasts, localizedTexts, symbolCharacters, header.Strip, pages.ElementOf,
            hostWindow is null ? null : new WindowButtons(hostWindow, localizedTexts, symbolCharacters).Row);

        if (hostWindow is not null) {
            shell.TabStrip.Connect(hostWindow);
        }

        return new() {
            ErrorReport = new ErrorReport(errors),
            Toasts = toasts,
            ShellInput = new Input.ShellInput(shell, [.. header.PopUpLists, .. tree.PopUpLists],
                Input.ShortcutSystems.Running()),
            Window = tree.Window,
        };
    }

    /// <summary>
    /// Reports each settings file in <paramref name="names"/> after the work that called <see cref="Start"/> is done.
    /// The report runs as the next work of the caller's synchronization context, or at once on the thread pool when
    /// the caller has none.
    /// </summary>
    /// <param name="errors">The error reporter that raises the notifications.</param>
    /// <param name="names">The names of the settings files that could not be read.</param>
    private static async Task ReportUnreadableAfterStart(IErrorReporter errors, List<string> names) {
        await Task.Yield();
        names.ForEach(errors.ReportUnreadableSettings);
    }

    /// <summary>
    /// The informational version of this assembly.
    /// </summary>
    private static string InformationalVersion() =>
        typeof(AppStart).Assembly.GetCustomAttribute<AssemblyInformationalVersionAttribute>()!.InformationalVersion;

    /// <summary>
    /// <see cref="BuildKind.Browser"/> when the app runs in a web browser, else <see cref="BuildKind.Desktop"/>.
    /// </summary>
    private static BuildKind RunningBuildKind() => OperatingSystem.IsBrowser() ? BuildKind.Browser : BuildKind.Desktop;
}