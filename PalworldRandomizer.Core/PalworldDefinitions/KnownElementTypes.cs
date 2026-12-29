namespace PalworldRandomizer.Core.PalworldDefinitions;

/// <summary>
/// The element types that the game had when this app was made. The app takes the types from the game files, and this
/// list only tells a loss, which goes to the error log, from what a new type never had.
/// </summary>
public static class KnownElementTypes {
    /// <summary>The names of the types in the game data. Leaf is Grass in English, for example.</summary>
    public static IReadOnlyList<string> All { get; } = Array.AsReadOnly<string>([
        "Normal", "Fire", "Water", "Leaf", "Electricity", "Ice", "Earth", "Dark", "Dragon",
    ]);
}