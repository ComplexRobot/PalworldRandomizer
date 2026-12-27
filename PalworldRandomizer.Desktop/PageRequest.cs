using System.Text.Json;
using System.Text.Json.Serialization;

namespace PalworldRandomizer.Desktop;

/// <summary>
/// A request of the page about the game files. The page sends it as one line of JSON text, in which Kind names the type
/// of the request.
/// </summary>
/// <param name="Request">The number that the page gave the request.</param>
[JsonPolymorphic(TypeDiscriminatorPropertyName = "Kind")]
[JsonDerivedType(typeof(Load), nameof(Load))]
[JsonDerivedType(typeof(Stop), nameof(Stop))]
public abstract record PageRequest(int Request) {
    /// <summary>
    /// Refuses a request with a missing, an unknown or a doubled part, and takes the parts in any order.
    /// </summary>
    private static readonly JsonSerializerOptions _options =
        new(JsonSerializerOptions.Strict) { AllowOutOfOrderMetadataProperties = true };

    /// <summary>
    /// Reads the request in <paramref name="line"/>. Throws <see cref="InvalidDataException"/> with the line and what
    /// is wrong with it when it holds none.
    /// </summary>
    public static PageRequest Read(string line) {
        try {
            return JsonSerializer.Deserialize<PageRequest>(line, _options) ?? throw new JsonException("It is null.");
        } catch (JsonException fault) {
            throw NoRequest(line, fault);
        } catch (NotSupportedException fault) {
            // The serializer throws this one for an object without a Kind.
            throw NoRequest(line, fault);
        }
    }

    /// <summary>
    /// The error for a line in which <paramref name="fault"/> was found.
    /// </summary>
    private static InvalidDataException NoRequest(string line, Exception fault) =>
        new($"The page sent a line that is no request: {line}", fault);

    /// <summary>
    /// Asks to test both files and to load the game data from them when both pass.
    /// </summary>
    /// <param name="Request">The number that the page gave the request.</param>
    /// <param name="SavedGameVersion">The game version of the last loading, empty before the first.</param>
    /// <param name="Archive">The path of the archive.</param>
    /// <param name="Mappings">The path of the mapping file.</param>
    public sealed record Load(int Request, string SavedGameVersion, string Archive, string Mappings)
        : PageRequest(Request);

    /// <summary>
    /// Asks to end the work on a request.
    /// </summary>
    /// <param name="Request">The number of the request to end.</param>
    public sealed record Stop(int Request) : PageRequest(Request);
}