using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// The texts of the name tables in one language, which give the names of the characters.
/// </summary>
/// <param name="pals">The texts for the pals by their IDs, with case ignored.</param>
/// <param name="humans">The texts for the humans by their IDs, with case ignored.</param>
public sealed class NameTexts(IReadOnlyDictionary<string, string?> pals, IReadOnlyDictionary<string, string?> humans) {
    /// <summary>
    /// The name of the <paramref name="character"/> with the internal name <paramref name="key"/> as the game has it,
    /// without spaces around it, or null when the game has no text for it or only a placeholder. The text is the one of
    /// <see cref="CharacterData.OverrideNameTextId"/>, or else for a pal the one of <c>PAL_NAME_</c> and the key.
    /// </summary>
    public string? NameOf(string key, CharacterData character) {
        string? text = character.IsPal
            ? TextOf(pals, character.OverrideNameTextId) ?? TextOf(pals, $"{NameAffixes.PalNameTextPrefix}{key}")
            : TextOf(humans, character.OverrideNameTextId);
        return Usable(text);
    }

    /// <summary>
    /// The <paramref name="text"/> of the game without spaces around it, or null when it is missing, empty or only a
    /// placeholder.
    /// </summary>
    internal static string? Usable(string? text) =>
        text?.Trim() is { Length: > 0 } trimmed && !NamePatterns.PlaceholderRegex().IsMatch(trimmed) ? trimmed : null;

    /// <summary>
    /// The text of <paramref name="texts"/> with that ID, or null when the ID is null or has no text.
    /// </summary>
    private static string? TextOf(IReadOnlyDictionary<string, string?> texts, string? textId) =>
        textId is null ? null : texts.GetValueOrDefault(textId);
}