using System.Text;
using System.Text.Json;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Wire;

namespace PalworldRandomizer.AppProcess;

/// <summary>
/// The channel between the app and the page of the desktop host, which started its process: one JSON
/// <see cref="Frame"/> a line on the standard input and output, in UTF-8. Is the window of the host for the app.
/// </summary>
/// <param name="input">The standard input, from which the page's frames come.</param>
/// <param name="output">The standard output, to which the app's frames go.</param>
internal sealed class HostChannel(Stream input, Stream output) : IHostWindow {
    /// <summary>
    /// The reader of the page's frames.
    /// </summary>
    private readonly StreamReader _reader = new(input, new UTF8Encoding(false));

    /// <summary>
    /// The writer of the app's frames, which hands on each line at once. Ends a line with a line feed alone, because
    /// the shell plugin of Tauri counts a carriage return as the end of a line of its own.
    /// </summary>
    private readonly StreamWriter _writer = new(output, new UTF8Encoding(false)) { AutoFlush = true, NewLine = "\n" };

    /// <summary>
    /// Whether the window is maximized, as the page last told. The thread that takes the frames sets it.
    /// </summary>
    private volatile bool _isMaximized;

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
    /// Hands the page the text of an update message.
    /// </summary>
    public void Update(string message) => Write(FrameKind.Update, message);

    /// <summary>
    /// Takes each frame of the page, its reports and errors for <paramref name="link"/>, until the host ends, which
    /// closes the standard input.
    /// </summary>
    /// <exception cref="InvalidDataException">A line is no frame or a frame of a kind that the page does not send.
    /// </exception>
    public void TakeFrames(RendererLink link) {
        while (_reader.ReadLine() is { } line) {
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
                    throw new InvalidDataException($"The page sent a frame of the kind {frame.Kind}.");
            }
        }
    }

    /// <summary>
    /// Writes a frame of <paramref name="kind"/> with <paramref name="text"/> as one line.
    /// </summary>
    private void Write(FrameKind kind, string text = "") =>
        _writer.WriteLine(JsonSerializer.Serialize(new(kind, text), FrameJson.Default.Frame));
}