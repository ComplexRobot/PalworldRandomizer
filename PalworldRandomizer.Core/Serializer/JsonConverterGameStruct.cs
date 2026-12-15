using Newtonsoft.Json;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Converts and expands <see cref="GameStruct">GameStructs</see> to and from json.
/// </summary>
public class JsonConverterGameStruct : JsonConverter {
    /// <summary>
    /// Recursively reads and expands json into values and <see cref="GameStruct"/>'s
    /// <see cref="GameStruct.Properties">Properties</see>.
    /// </summary>
    public override object? ReadJson(JsonReader reader, Type objectType, object? existingValue,
        JsonSerializer serializer) => ReadValue(reader);

    /// <summary>
    /// Reads past comments and an unread start, then reads the value at the reader's token: a
    /// <see cref="GameStruct"/> for an object, a lazy sequence for an array, an <see cref="int"/> for an integer,
    /// a <see cref="float"/> for a float, and the token's own value for the other value tokens.
    /// </summary>
    private static object? ReadValue(JsonReader reader) {
        while (reader.TokenType is JsonToken.None or JsonToken.Comment) {
            if (!reader.Read()) {
                throw new Exception("Unexpected end when reading object.");
            }
        }

        return reader.TokenType switch {
            JsonToken.StartObject => ReadObject(reader),
            JsonToken.StartArray => ReadList(reader),
            JsonToken.Integer => Convert.ToInt32(reader.Value),
            JsonToken.Float => Convert.ToSingle(reader.Value),
            JsonToken.String or JsonToken.Boolean or JsonToken.Undefined
                or JsonToken.Null or JsonToken.Date or JsonToken.Bytes => reader.Value,
            var x => throw new Exception($"Unexpected token when converting object: '{x}'"),
        };
    }

    /// <summary>
    /// Reads the properties of a json object into a new <see cref="GameStruct"/>, skipping comments.
    /// </summary>
    private static object ReadObject(JsonReader reader) {
        var gameStruct = new GameStruct();

        while (reader.Read()) {
            switch (reader.TokenType) {
                case JsonToken.PropertyName:
                    string propertyName = (string)reader.Value!;

                    if (!reader.Read()) {
                        throw new Exception("Unexpected end when reading object.");
                    }

                    gameStruct.Properties.Add(propertyName, ReadValue(reader));
                    break;

                case JsonToken.Comment:
                    break;

                case JsonToken.EndObject:
                    return gameStruct;
            }
        }

        throw new Exception("Unexpected end when reading object.");
    }

    /// <summary>
    /// Reads the values of a json array into a list and returns them as a lazy sequence, skipping comments.
    /// </summary>
    private static object ReadList(JsonReader reader) {
        List<object?> list = [];

        while (reader.Read()) {
            switch (reader.TokenType) {
                case JsonToken.Comment:
                    break;

                default:
                    list.Add(ReadValue(reader));
                    break;

                case JsonToken.EndArray:
                    return list.Select(x => x);
            }
        }

        throw new Exception("Unexpected end when reading object.");
    }

    /// <summary>
    /// Writes the <see cref="GameStruct"/>'s <see cref="GameStruct.Properties">Properties</see>.
    /// </summary>
    public override void WriteJson(JsonWriter writer, object? value, JsonSerializer serializer) =>
        serializer.Serialize(writer, ((GameStruct?)value)?.Properties);

    /// <summary>
    /// Check if this can convert a type.
    /// </summary>
    /// <returns>
    /// <see langword="true"/> if <see cref="GameStruct"/>, <see langword="false"/> otherwise.
    /// </returns>
    public override bool CanConvert(Type objectType) => objectType == typeof(GameStruct);
}