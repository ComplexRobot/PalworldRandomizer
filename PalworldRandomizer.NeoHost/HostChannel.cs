using System.Text.Json;
using PalworldRandomizer.Photino;
using PalworldRandomizer.WebWindow;

namespace PalworldRandomizer.NeoHost;

/// <summary>
/// Takes the messages of the page's host script on the window's thread, as the Photino host does.
/// </summary>
/// <param name="frame">The frame of the window that shows the page.</param>
/// <param name="sender">The sender of the app's updates to the page.</param>
/// <param name="app">The app.</param>
/// <param name="reveal">Shows the page once its whole UI shows.</param>
internal sealed class HostChannel(WindowFrame frame, PageSender sender, RunningApp app, Action reveal) {
    /// <summary>
    /// The start of the text of the phase that ends once the whole UI shows.
    /// </summary>
    private const string _uiShown = "UIShown ";

    /// <summary>
    /// Handles the message in <paramref name="json"/>, a string that starts with the tag of its kind.
    /// </summary>
    public void Receive(string json) {
        using var document = JsonDocument.Parse(json);
        string message = document.RootElement.GetString() ?? "";
        string[] parts = message.Split(':', 2);
        string text = parts.ElementAtOrDefault(1) ?? "";

        switch (Enum.Parse<HostMessageKind>(parts[0])) {
            case HostMessageKind.Ready:
                sender.Start();
                break;
            case HostMessageKind.Report:
                app.Run(started => started.Receive(text));
                break;
            case HostMessageKind.Error:
                app.Run(started => started.ReportError(text));
                break;
            case HostMessageKind.Phase:
                if (text.StartsWith(_uiShown, StringComparison.Ordinal)) {
                    reveal();
                }

                StartLog.Write(text);
                break;
            case HostMessageKind.DragStart:
                frame.StartDrag(text);
                break;
        }
    }
}
