using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Finds out which element types and kinds of work suitability the loaded game has, and what the character tables lack
/// of them for the lists of the page.
/// </summary>
/// <param name="characters">The characters of the game.</param>
internal sealed class ListColumns(IReadOnlyCollection<CharacterData> characters) {
    /// <summary>
    /// The name of every element type, in the order of the enum in the mapping file of <paramref name="files"/>.
    /// </summary>
    public static IReadOnlyList<string> ElementTypes(VfsFileProvider files) =>
        files.MappingsForGame?.Enums.GetValueOrDefault(ElementEnum.Name) is { } choices
            ? [.. choices.OrderBy(choice => choice.Key).Select(choice => choice.Value).Where(name =>
                name != ElementEnum.None && !name.EndsWith(ElementEnum.End, StringComparison.Ordinal))]
            : [];

    /// <summary>
    /// The name of every kind of work suitability, in the order of the columns with their levels.
    /// </summary>
    public IReadOnlyList<string> WorkKinds() =>
        [.. characters.SelectMany(character => character.WorkSuitabilities.Keys).Distinct()];

    /// <summary>
    /// Notes in <paramref name="faults"/> each column with an element type or with a known kind of work suitability
    /// that characters lack, and each element type there that is none of <paramref name="elementTypes"/>. A new kind
    /// that some characters lack is no fault.
    /// </summary>
    public void Check(IReadOnlyList<string> elementTypes, ListFaults faults) {
        CheckElements(CharacterColumns.ElementType1, [.. characters.Select(character => character.ElementType1)]);
        CheckElements(CharacterColumns.ElementType2, [.. characters.Select(character => character.ElementType2)]);

        foreach (string kind in KnownWorkKinds.All) {
            CheckColumn($"{CharacterColumns.WorkSuitabilityStart}{kind}",
                characters.Count(character => !character.WorkSuitabilities.ContainsKey(kind)));
        }

        void CheckElements(string column, string?[] values) {
            CheckColumn(column, values.Count(value => value is null));

            foreach (string value in values.OfType<string>().Except([.. elementTypes, ElementEnum.None])
                .Order(StringComparer.Ordinal)) {
                faults.Add($"The mapping file does not list the element type '{value}' in the column '{column}'. "
                    + $"Characters concerned: {values.Count(held => held == value)}.");
            }
        }

        void CheckColumn(string column, int lackingCount) {
            if (lackingCount > 0) {
                faults.Add($"The column '{column}' cannot be read. Characters concerned: {lackingCount}.");
            }
        }
    }
}