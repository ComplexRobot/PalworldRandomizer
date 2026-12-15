using Newtonsoft.Json;

namespace PalworldRandomizer.Core.Serializer;

// Needed because the default json writer always adds a decimal point with a trailing zero otherwise
/// <summary>
/// Json.NET converter that writes a <see cref="decimal"/> with <see cref="decimal.ToString()"/>, so a whole number is
/// written without ".0". Reading is not supported.
/// </summary>
public class JsonWriterDecimal : JsonConverter<decimal> {
    /// <inheritdoc/>
    /// <remarks>Not supported: always throws <see cref="NotImplementedException"/>.</remarks>
    public override decimal ReadJson(JsonReader reader, Type objectType, decimal existingValue,
        bool hasExistingValue, JsonSerializer serializer) => throw new NotImplementedException();
    /// <inheritdoc/>
    /// <remarks>Writes the output of <see cref="decimal.ToString()"/> as a raw JSON value.</remarks>
    public override void WriteJson(JsonWriter writer, decimal value, JsonSerializer serializer)
        => writer.WriteRawValue(value.ToString());
}