using System.Collections.Frozen;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.WebWindow;

namespace PalworldRandomizer.Photino;

/// <summary>
/// Takes the messages of the page's host script through Photino on the window's thread: does to the window what the
/// page asks for, logs the errors of the page and writes the phases of the start that end in the page.
/// </summary>
/// <param name="frame">The frame of the window that shows the page.</param>
/// <param name="errors">The error log of the app.</param>
internal sealed class HostChannel(WindowFrame frame, IErrorLog errors) {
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
    /// Handles the message, which starts with the tag of its kind. Logs a message with an unknown tag as an error. The
    /// window buttons act from a thread of the pool, so that the window does not close inside the call of its web view.
    /// </summary>
    public void Receive(object? _, string message) {
        string[] parts = message.Split(_separator, 2);
        string text = parts.ElementAtOrDefault(1) ?? "";

        if (!_kinds.TryGetValue(parts[0], out HostMessageKind kind)) {
            errors.AppendPageError("The page handed the host a message of no known kind: " + message);
            return;
        }

        switch (kind) {
            case HostMessageKind.Error:
                errors.AppendPageError(text);
                break;
            case HostMessageKind.Phase:
                StartLog.Write(text);
                break;
            case HostMessageKind.Minimize:
                _ = Task.Run(frame.Minimize);
                break;
            case HostMessageKind.ToggleMaximized:
                _ = Task.Run(() => frame.IsMaximized = !frame.IsMaximized);
                break;
            case HostMessageKind.Close:
                _ = Task.Run(frame.Close);
                break;
            case HostMessageKind.DragStart:
                frame.StartDrag(text);
                break;
            case HostMessageKind.DragTo:
                frame.DragTo(text);
                break;
        }
    }
}