using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Startup;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// The link of the started app to a renderer that draws its window from update messages: draws the window through the
/// host, takes the renderer's reports and queries, and logs the errors that the renderer met. Is made and used on the
/// thread that the app runs on, whose synchronization context runs the work that each turn of the thread leaves. The
/// reports and the errors wait for the end of the current turn, so that the caller does not wait for their work.
/// </summary>
public sealed class RendererLink {
    /// <summary>
    /// The started app.
    /// </summary>
    private readonly StartedApp _started;

    /// <summary>
    /// The thread that the app runs on.
    /// </summary>
    private readonly AppThread _thread;

    /// <summary>
    /// The drawing that writes the updates and takes the reports.
    /// </summary>
    private readonly WireDrawing _drawing;

    /// <summary>
    /// The receiver that reads each report and rejects stale ones.
    /// </summary>
    private readonly ReportReceiver _receiver = new();

    /// <summary>
    /// Links <paramref name="started"/> to the renderer that <paramref name="apply"/> hands each update.
    /// </summary>
    /// <param name="started">The started app.</param>
    /// <param name="apply">Hands the renderer the text of an update message without waiting for it to apply it.</param>
    /// <exception cref="InvalidOperationException">The thread has no synchronization context.</exception>
    public RendererLink(StartedApp started, Action<string> apply) {
        _started = started;
        _thread = new(started.ErrorReport);
        _drawing = new(apply, _thread);
    }

    /// <summary>
    /// Draws the window of the app. Its first update goes out at the end of the current turn of the thread.
    /// </summary>
    public void Draw() => _ = new TreeRenderer<WireNode>(_drawing).Draw(_started.Window);

    /// <summary>
    /// Hands the report in <paramref name="message"/> to the element that it is of at the end of the current turn of
    /// the thread. Reports the error of a message that is no valid report, is stale or is of a node that takes no such
    /// report, and every other error of the report's work, to the app's error report, which logs it.
    /// </summary>
    public void Receive(string message) => _thread.Post(() => _receiver.Receive(message, _drawing));

    /// <summary>
    /// The decision on the query in <paramref name="message"/>, which the shell input of the app makes.
    /// </summary>
    /// <exception cref="InvalidDataException">The message is no valid query.</exception>
    public string Answer(string message) => QueryAnswerer.Answer(message, _started.ShellInput);

    /// <summary>
    /// Reports the error that the renderer met, given by its text, to the app's error report, which logs it, at the end
    /// of the current turn of the thread.
    /// </summary>
    public void ReportError(string text) =>
        _thread.Post(() => _started.ErrorReport.Report(new RendererException(text)));
}