using System.Threading.Channels;
using PalworldRandomizer.WebWindow;
using Photino.NET;

namespace PalworldRandomizer.Photino;

/// <summary>
/// Sends messages to the page of <paramref name="window"/> in their order from a thread of the pool. The app's thread
/// never sends one itself, because Photino's send waits for the thread of the window, which may be waiting for the
/// app's thread.
/// </summary>
/// <param name="window">The window that shows the page.</param>
internal sealed class PageSender(PhotinoWindow window) {
    /// <summary>
    /// The messages that wait to be sent.
    /// </summary>
    private readonly Channel<string> _messages = Channel.CreateUnbounded<string>();

    /// <summary>
    /// Adds the message of <paramref name="kind"/> with <paramref name="text"/> to those that wait to be sent, and
    /// returns at once.
    /// </summary>
    public void Send(PageMessageKind kind, string text) => _ = _messages.Writer.TryWrite($"{kind}:{text}");

    /// <summary>
    /// Starts to send the messages, those that already wait first. Is called once the page takes messages.
    /// </summary>
    public void Start() => _ = Task.Run(async () => {
        await foreach (string message in _messages.Reader.ReadAllAsync()) {
            StartLog.Write($"send:{message.Length} {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");
            window.SendWebMessage(message);
            StartLog.Write($"sent:{message.Length} {DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()}");
        }
    });
}