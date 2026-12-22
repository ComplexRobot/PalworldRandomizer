using System.Collections.Concurrent;
using System.Text.Encodings.Web;
using System.Text.Json;
using NeoAstra;

namespace PalworldRandomizer.NeoHost;

/// <summary>
/// Sends messages to the page in their order on the thread of the window.
/// </summary>
/// <param name="dispatcher">The dispatcher of the window's thread.</param>
internal sealed class PageSender(NeoDispatcher dispatcher) {
    /// <summary>
    /// The messages that wait to be sent.
    /// </summary>
    private readonly ConcurrentQueue<string> _messages = new();

    /// <summary>
    /// Whether the page takes messages.
    /// </summary>
    private volatile bool _isReady;

    /// <summary>
    /// The web view that shows the page, once it opened.
    /// </summary>
    public NeoAstra.NeoAstra? View { get; set; }

    /// <summary>
    /// Adds <paramref name="message"/> to those that wait to be sent, and returns at once.
    /// </summary>
    public void Send(string message) {
        _messages.Enqueue(message);

        if (_isReady) {
            dispatcher.Post(SendWaiting);
        }
    }

    /// <summary>
    /// Starts to send the messages, those that already wait first. Is called on the window's thread once the page takes
    /// messages.
    /// </summary>
    public void Start() {
        _isReady = true;
        SendWaiting();
    }

    /// <summary>
    /// Sends the messages that wait.
    /// </summary>
    private void SendWaiting() {
        while (View is not null && _messages.TryDequeue(out string? message)) {
            _ = View.PostMessageAsync(
                $"\"{JsonEncodedText.Encode(message, JavaScriptEncoder.UnsafeRelaxedJsonEscaping)}\"");
        }
    }
}
