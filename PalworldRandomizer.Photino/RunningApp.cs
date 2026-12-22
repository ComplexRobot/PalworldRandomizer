using Nito.AsyncEx;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.Presentation.Wire;
using PalworldRandomizer.WebWindow;

namespace PalworldRandomizer.Photino;

/// <summary>
/// The app below the UI, which runs on a thread of its own from its making on.
/// </summary>
internal sealed class RunningApp : IDisposable {
    /// <summary>
    /// The thread that the app runs on.
    /// </summary>
    private readonly AsyncContextThread _thread = new();

    /// <summary>
    /// The link of the app to the renderer, once the app started.
    /// </summary>
    private readonly Task<RendererLink> _link;

    /// <summary>
    /// Starts the app, which hands its messages to the page to <paramref name="sender"/>. Ends the process with the
    /// error when the app does not start.
    /// </summary>
    public RunningApp(PageSender sender) {
        _link = _thread.Factory.Run(() => Start(sender));
        _ = _link.ContinueWith(static failed => Environment.FailFast("The app did not start.", failed.Exception),
            CancellationToken.None, TaskContinuationOptions.OnlyOnFaulted, TaskScheduler.Default);
    }

    /// <summary>
    /// Runs <paramref name="action"/> on the link of the app on the app's thread, once the app started, after the
    /// actions before it.
    /// </summary>
    public void Run(Action<RendererLink> action) => _ = _thread.Factory.Run(async () => action(await _link));

    /// <inheritdoc/>
    public void Dispose() => _thread.Dispose();

    /// <summary>
    /// Starts the app with its settings in files and its errors in <c>error-log.txt</c>, and draws its window through
    /// <paramref name="sender"/>, which keeps the messages until the page takes them.
    /// </summary>
    private static RendererLink Start(PageSender sender) {
        StartedApp started = new AppStart().Start(FolderSettingsStorage.InAppData(), new AppDataErrorLog());
        SendButtonNames(started.Window, sender);
        started.Window.Changed += (_, _) => SendButtonNames(started.Window, sender);
        RendererLink link = new(started, update => sender.Send(PageMessageKind.Update, update));
        link.Draw();
        StartLog.End(StartPhase.AppStarted);
        return link;
    }

    /// <summary>
    /// Hands the page through <paramref name="sender"/> the accessible name of each window button from
    /// <paramref name="window"/>.
    /// </summary>
    private static void SendButtonNames(WindowElement window, PageSender sender) {
        sender.Send(PageMessageKind.ButtonName, $"{HostMessageKind.Minimize} {window.MinimizeButtonName}");
        sender.Send(PageMessageKind.ButtonName, $"{HostMessageKind.Maximize} {window.MaximizeButtonName}");
        sender.Send(PageMessageKind.ButtonName, $"{HostMessageKind.Close} {window.CloseButtonName}");
    }
}