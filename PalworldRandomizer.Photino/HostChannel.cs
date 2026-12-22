using System.Collections.Frozen;
using PalworldRandomizer.WebWindow;
using Photino.NET;

namespace PalworldRandomizer.Photino;

/// <summary>
/// Takes the messages of the page's host script through Photino on the window's thread: starts the app once the page
/// shows its splash, hands the renderer's reports and errors to the app's link on the app's thread, starts to send the
/// app's updates once the page is ready, writes the phases of the start that end in the page, and minimizes, maximizes,
/// closes, moves and resizes the window for its buttons, its move area and its resize handles.
/// </summary>
/// <param name="window">The window that shows the page.</param>
/// <param name="sender">The sender of the app's updates to the page.</param>
/// <param name="app">The app, which starts when it is first asked for.</param>
internal sealed class HostChannel(PhotinoWindow window, PageSender sender, Lazy<RunningApp> app) {
    /// <summary>
    /// The character between the tag of a message and its text.
    /// </summary>
    private const char _separator = ':';

    /// <summary>
    /// The kind of each tag.
    /// </summary>
    private static readonly FrozenDictionary<string, HostMessageKind> _kinds =
        Enum.GetValues<HostMessageKind>().ToFrozenDictionary(static kind => kind.ToString());

    /// <summary>
    /// The frame that the page draws for the window.
    /// </summary>
    private readonly WindowFrame _frame = new(window);

    /// <summary>
    /// Handles the message, which starts with the tag of its kind. Reports a message with an unknown tag to the app's
    /// error log.
    /// </summary>
    public void Receive(object? _, string message) {
        string[] parts = message.Split(_separator, 2);
        string text = parts.ElementAtOrDefault(1) ?? "";

        if (!_kinds.TryGetValue(parts[0], out HostMessageKind kind)) {
            app.Value.Run(started => started.ReportError("The page handed the host a message of no known kind: "
                + message));
            return;
        }

        switch (kind) {
            case HostMessageKind.Shown:
                _ = app.Value;
                break;
            case HostMessageKind.Ready:
                StartLog.Write($"ready {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");
                sender.Start();
                break;
            case HostMessageKind.Report:
                app.Value.Run(started => started.Receive(text));
                break;
            case HostMessageKind.Error:
                app.Value.Run(started => started.ReportError(text));
                break;
            case HostMessageKind.Phase:
                StartLog.Write(text);
                break;
            case HostMessageKind.Minimize:
                window.SetMinimized(true);
                break;
            case HostMessageKind.Maximize:
                _frame.ToggleMaximized();
                break;
            case HostMessageKind.Close:
                window.Close();
                break;
            case HostMessageKind.DragStart:
                _frame.StartDrag(text);
                break;
            case HostMessageKind.DragTo:
                _frame.DragTo(text);
                break;
        }
    }
}