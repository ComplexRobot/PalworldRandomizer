using System.Text;
using System.Text.Json;
using PalworldRandomizer.Presentation.Wire;

namespace PalworldRandomizer.Electron;

/// <summary>
/// The channel between the app and the Electron host's main process: one JSON <see cref="Frame"/> a line on the
/// standard input and output of the app's .NET process, in UTF-8.
/// </summary>
/// <param name="input">The standard input, from which the host's frames come.</param>
/// <param name="output">The standard output, to which the app's frames go.</param>
internal sealed class ElectronChannel(Stream input, Stream output) {
    /// <summary>
    /// The reader of the host's frames.
    /// </summary>
    private readonly StreamReader _reader = new(input, new UTF8Encoding(false));

    /// <summary>
    /// The writer of the app's frames, which hands each line to the host at once.
    /// </summary>
    private readonly StreamWriter _writer = new(output, new UTF8Encoding(false)) { AutoFlush = true };

    /// <summary>
    /// Hands the host the text of an update message.
    /// </summary>
    public void Apply(string message) => Write(new(FrameKind.Update, message));

    /// <summary>
    /// Hands <paramref name="link"/> each frame of the host until the host closes the standard input, and answers each
    /// query before it reads the next frame. The task ends once the input ends.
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
                case FrameKind.Ask:
                    Write(new(FrameKind.Answer, link.Answer(frame.Text)));
                    break;
                case FrameKind.Fail:
                    link.ReportError(frame.Text);
                    break;
                case FrameKind.Update:
                case FrameKind.Answer:
                default:
                    throw new InvalidDataException($"The host sent a frame of the kind {frame.Kind}.");
            }
        }
    }

    /// <summary>
    /// Writes <paramref name="frame"/> as one line.
    /// </summary>
    private void Write(Frame frame) => _writer.WriteLine(JsonSerializer.Serialize(frame, FrameJson.Default.Frame));
}
