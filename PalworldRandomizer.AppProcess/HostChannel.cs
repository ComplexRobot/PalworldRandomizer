using System.Text;
using System.Text.Json;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Wire;

namespace PalworldRandomizer.AppProcess;

/// <summary>
/// The channel between the app and the desktop host that started its process: one JSON <see cref="Frame"/> a line on
/// the standard input and output, in UTF-8. Is the window of the host for the app.
/// </summary>
/// <param name="input">The standard input, from which the host's frames come.</param>
/// <param name="output">The standard output, to which the app's frames go.</param>
internal sealed class HostChannel(Stream input, Stream output) : IHostWindow {
    /// <summary>
    /// The reader of the host's frames.
    /// </summary>
    private readonly StreamReader _reader = new(input, new UTF8Encoding(false));

    /// <summary>
    /// The writer of the app's frames, which hands each line to the host at once.
    /// </summary>
    private readonly StreamWriter _writer = new(output, new UTF8Encoding(false)) { AutoFlush = true };

    /// <summary>
    /// Whether the window is maximized, as the host last told.
    /// </summary>
    private bool _isMaximized;

    /// <inheritdoc/>
    public bool IsMaximized {
        get => _isMaximized;
        set => Write(value ? FrameKind.Maximize : FrameKind.Restore);
    }

    /// <inheritdoc/>
    public void Minimize() => Write(FrameKind.Minimize);

    /// <inheritdoc/>
    public void Close() => Write(FrameKind.Close);

    /// <summary>
    /// Hands the host the text of an update message.
    /// </summary>
    public void Apply(string message) => Write(FrameKind.Update, message);

    /// <summary>
    /// Takes each frame of the host, its reports and errors for <paramref name="link"/>, until the host closes the
    /// standard input or ends.
    /// </summary>
    /// <exception cref="InvalidDataException">A line is no frame or a frame of a kind that the host does not send.
    /// </exception>
    public async Task CarryAsync(RendererLink link) {
        while (await _reader.ReadLineAsync() is { } line) {
            Frame frame = JsonSerializer.Deserialize(line, FrameJson.Default.Frame)
                ?? throw new InvalidDataException($"The line {line} holds no frame.");

            switch (frame.Kind) {
                case FrameKind.Report:
                    link.Receive(frame.Text);
                    break;
                case FrameKind.Error:
                    link.ReportError(frame.Text);
                    break;
                case FrameKind.Maximized:
                    _isMaximized = bool.Parse(frame.Text);
                    break;
                default:
                    throw new InvalidDataException($"The host sent a frame of the kind {frame.Kind}.");
            }
        }
    }

    /// <summary>
    /// Writes a frame of <paramref name="kind"/> with <paramref name="text"/> as one line.
    /// </summary>
    private void Write(FrameKind kind, string text = "") =>
        _writer.WriteLine(JsonSerializer.Serialize(new(kind, text), FrameJson.Default.Frame));
}