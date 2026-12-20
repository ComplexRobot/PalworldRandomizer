using System.Buffers;
using System.Text;
using System.Text.Json;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// Writes the text of a message that presentation sends a renderer with <see cref="Utf8JsonWriter"/>, which reads no
/// type through reflection, so that the writing holds where trimming removed what reflection reads.
/// </summary>
internal static class MessageText {
    /// <summary>
    /// The text of the message whose tag is <paramref name="kind"/>, with this build's version and the fields that
    /// <paramref name="fields"/> writes after them.
    /// </summary>
    public static string Write(string kind, Action<Utf8JsonWriter> fields) {
        ArrayBufferWriter<byte> buffer = new();
        using Utf8JsonWriter writer = new(buffer);
        writer.WriteStartObject();
        writer.WriteString(WireField.Kind, kind);
        writer.WriteNumber(WireField.Version, WireProtocol.Version);
        fields(writer);
        writer.WriteEndObject();
        writer.Flush();
        return Encoding.UTF8.GetString(buffer.WrittenSpan);
    }
}