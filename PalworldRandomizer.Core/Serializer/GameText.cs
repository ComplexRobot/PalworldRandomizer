using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Judges the texts of the game, whichever table holds them.
/// </summary>
internal static class GameText {
    /// <summary>
    /// The <paramref name="text"/> of the game without spaces around it, or null when it is missing, empty or only a
    /// placeholder.
    /// </summary>
    public static string? Usable(string? text) =>
        text?.Trim() is { Length: > 0 } trimmed && !NamePatterns.PlaceholderRegex().IsMatch(trimmed) ? trimmed : null;
}