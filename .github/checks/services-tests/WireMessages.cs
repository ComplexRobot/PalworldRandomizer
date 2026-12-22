using System.Text.Json;

namespace ServicesTests;

/// <summary>
/// Reads the update messages and writes the report messages of the tests that stand in for a renderer.
/// </summary>
internal static class WireMessages {
    /// <summary>
    /// The operations of the update message, each cloned out of the parsed message.
    /// </summary>
    public static List<JsonElement> Operations(string update) {
        using var message = JsonDocument.Parse(update);
        return [.. message.RootElement.GetProperty("Operations").EnumerateArray().Select(static item => item.Clone())];
    }

    /// <summary>
    /// The kind of the operation.
    /// </summary>
    public static string Kind(JsonElement operation) => operation.GetProperty("Kind").GetString() ?? "";

    /// <summary>
    /// Whether the operation sets the input policy.
    /// </summary>
    public static bool IsPolicy(JsonElement operation) => Kind(operation) == "SetInputPolicy";

    /// <summary>
    /// The key presses that the input policy names, in its order.
    /// </summary>
    public static List<JsonElement> KeyPressesOf(JsonElement policy) =>
        [.. policy.GetProperty("KeyPresses").EnumerateArray()];

    /// <summary>
    /// The key of the key press.
    /// </summary>
    public static string KeyOf(JsonElement keyPress) => keyPress.GetProperty("Key").GetString() ?? "";

    /// <summary>
    /// The modifier keys of the key press, in its order.
    /// </summary>
    public static List<string> ModifiersOf(JsonElement keyPress) =>
        [.. keyPress.GetProperty("Modifiers").EnumerateArray().Select(static modifier => modifier.GetString() ?? "")];

    /// <summary>
    /// The report message with the sequence and the report.
    /// </summary>
    public static string Report(int sequence, string report) =>
        $$"""{"Kind":"Report","Version":1,"Sequence":{{sequence}},"Report":{{report}}}""";

    /// <summary>
    /// The report message of a press of the key with the modifier keys, with whether the renderer canceled its default
    /// action.
    /// </summary>
    public static string KeyPressReport(int sequence, string key, IReadOnlyList<string> modifiers,
        bool defaultCanceled) {
        string report = JsonSerializer.Serialize(new {
            Kind = "KeyPressed",
            Key = key,
            Modifiers = modifiers,
            DefaultCanceled = defaultCanceled,
        });
        return Report(sequence, report);
    }
}