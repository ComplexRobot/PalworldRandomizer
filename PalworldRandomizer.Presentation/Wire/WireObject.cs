using System.Text.Json;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// One object of a message from a renderer, whose fields a reader takes one by one, each with a check of its value. The
/// object must hold each field once and no field that the reader leaves. A check that fails throws an
/// <see cref="InvalidDataException"/> that names the place of the value in the message, before the reader returns.
/// </summary>
internal sealed class WireObject {
    /// <summary>
    /// The place of the whole message, which the place of each value in it starts with.
    /// </summary>
    private const string _messagePlace = "message";

    /// <summary>
    /// The object.
    /// </summary>
    private readonly JsonElement _element;

    /// <summary>
    /// The place of the object in its message.
    /// </summary>
    private readonly string _place;

    /// <summary>
    /// The names of the fields that the reader has not taken yet.
    /// </summary>
    private readonly HashSet<string> _unread;

    /// <summary>
    /// Takes <paramref name="element"/>, which must be an object that holds each field once, at
    /// <paramref name="place"/> in its message.
    /// </summary>
    private WireObject(JsonElement element, string place) {
        if (element.ValueKind != JsonValueKind.Object) {
            throw new InvalidDataException($"{place} is not an object");
        }

        List<string> names = [.. element.EnumerateObject().Select(static field => field.Name)];
        _unread = [.. names];

        if (_unread.Count != names.Count) {
            throw new InvalidDataException($"{place} holds a field more than once");
        }

        _element = element;
        _place = place;
    }

    /// <summary>
    /// Reads <paramref name="message"/>, the text of a message, with <paramref name="read"/>.
    /// </summary>
    public static T Parse<T>(string message, Func<WireObject, T> read) {
        using JsonDocument document = ParseDocument(message);
        return Read(document.RootElement, _messagePlace, read);
    }

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold a text.
    /// </summary>
    public string Text(string name) {
        JsonElement value = Field(name);
        return value.ValueKind == JsonValueKind.String ? value.GetString()! : throw Mismatch(name, "a text");
    }

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold true or false.
    /// </summary>
    public bool Flag(string name) => Field(name).ValueKind switch {
        JsonValueKind.True => true,
        JsonValueKind.False => false,
        _ => throw Mismatch(name, "true or false"),
    };

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold a finite number.
    /// </summary>
    public double Finite(string name) {
        JsonElement value = Field(name);
        return value.ValueKind == JsonValueKind.Number && value.TryGetDouble(out double number)
            && double.IsFinite(number)
            ? number
            : throw Mismatch(name, "a finite number");
    }

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold a finite number of 0 or more.
    /// </summary>
    public double Size(string name) => Finite(name) is var size and >= 0 ? size : throw Mismatch(name, "0 or more");

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold a whole number from 1 to the largest
    /// <see cref="int"/>.
    /// </summary>
    public int PositiveInteger(string name) {
        JsonElement value = Field(name);
        return value.ValueKind == JsonValueKind.Number && value.TryGetInt32(out int number) && number > 0
            ? number
            : throw Mismatch(name, $"a whole number from 1 to {int.MaxValue}");
    }

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold one of the names of <paramref name="names"/>.
    /// </summary>
    public TEnum Choice<TEnum>(string name, EnumNames<TEnum> names) where TEnum : struct, Enum =>
        names.TryValue(Text(name), out TEnum value) ? value : throw Mismatch(name, "a known name");

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold a list of names of <paramref name="names"/>, each
    /// once.
    /// </summary>
    public IReadOnlyList<TEnum> Choices<TEnum>(string name, EnumNames<TEnum> names) where TEnum : struct, Enum {
        IReadOnlyList<TEnum> choices = Items(name, (item, place) => ChoiceOf(item, place, names));
        return choices.Distinct().Count() == choices.Count ? choices : throw Mismatch(name, "a list without repeats");
    }

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold an object, with <paramref name="read"/>.
    /// </summary>
    public T Nested<T>(string name, Func<WireObject, T> read) => Read(Field(name), PlaceOf(name), read);

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold a list of objects, each with <paramref name="read"/>.
    /// </summary>
    public IReadOnlyList<T> Objects<T>(string name, Func<WireObject, T> read) =>
        Items(name, (item, place) => Read(item, place, read));

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold an object whose field <see cref="WireField.Kind"/>
    /// names one of <paramref name="kinds"/>, with the reader of that kind.
    /// </summary>
    public T Tagged<T>(string name, IReadOnlyDictionary<string, Func<WireObject, T>> kinds) =>
        Nested(name, fields => kinds.TryGetValue(fields.Text(WireField.Kind), out Func<WireObject, T>? read)
            ? read(fields)
            : throw fields.Mismatch(WireField.Kind, "a known kind"));

    /// <summary>
    /// Reads the field <paramref name="name"/>, which must hold <paramref name="text"/>.
    /// </summary>
    public void Expect(string name, string text) {
        if (Text(name) != text) {
            throw Mismatch(name, text);
        }
    }

    /// <summary>
    /// Reads the field <see cref="WireField.Version"/>, which must hold <see cref="WireProtocol.Version"/>.
    /// </summary>
    public void ExpectVersion() {
        if (PositiveInteger(WireField.Version) != WireProtocol.Version) {
            throw Mismatch(WireField.Version, $"version {WireProtocol.Version}");
        }
    }

    /// <summary>
    /// Reads <paramref name="element"/>, an object at <paramref name="place"/> in its message, with
    /// <paramref name="read"/>, and fails when the object holds a field that the reader left.
    /// </summary>
    private static T Read<T>(JsonElement element, string place, Func<WireObject, T> read) {
        WireObject fields = new(element, place);
        T value = read(fields);

        if (fields._unread.Count > 0) {
            throw new InvalidDataException($"{place} holds the unknown fields {string.Join(", ", fields._unread)}");
        }

        return value;
    }

    /// <summary>
    /// The document of <paramref name="message"/>, which must be JSON.
    /// </summary>
    private static JsonDocument ParseDocument(string message) {
        try {
            return JsonDocument.Parse(message);
        } catch (JsonException exception) {
            throw new InvalidDataException($"The {_messagePlace} is not JSON: {exception.Message}", exception);
        }
    }

    /// <summary>
    /// The value that <paramref name="item"/>, at <paramref name="place"/> in its message, names, which must be one of
    /// the names of <paramref name="names"/>.
    /// </summary>
    private static TEnum ChoiceOf<TEnum>(JsonElement item, string place, EnumNames<TEnum> names)
        where TEnum : struct, Enum =>
        item.ValueKind == JsonValueKind.String && names.TryValue(item.GetString()!, out TEnum choice)
            ? choice
            : throw new InvalidDataException($"{place} is not a known name");

    /// <summary>
    /// The items of the list in the field <paramref name="name"/>, each read with <paramref name="read"/> from the
    /// item and its place in the message.
    /// </summary>
    private IReadOnlyList<T> Items<T>(string name, Func<JsonElement, string, T> read) {
        JsonElement list = Field(name);

        if (list.ValueKind != JsonValueKind.Array) {
            throw Mismatch(name, "a list");
        }

        return [.. list.EnumerateArray().Select((item, index) => read(item, $"{PlaceOf(name)}[{index}]"))];
    }

    /// <summary>
    /// The value of the field <paramref name="name"/>, which the object must hold and the reader must not have taken
    /// before.
    /// </summary>
    private JsonElement Field(string name) =>
        _unread.Remove(name) && _element.TryGetProperty(name, out JsonElement value)
            ? value
            : throw new InvalidDataException($"{_place} has no field {name}");

    /// <summary>
    /// The place of the field <paramref name="name"/> in the message.
    /// </summary>
    private string PlaceOf(string name) => $"{_place}.{name}";

    /// <summary>
    /// The error of the field <paramref name="name"/>, whose value is not <paramref name="expected"/>.
    /// </summary>
    private InvalidDataException Mismatch(string name, string expected) =>
        new($"{PlaceOf(name)} is not {expected}");
}