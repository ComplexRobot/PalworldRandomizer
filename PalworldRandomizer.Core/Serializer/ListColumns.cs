using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Finds out what the character tables lack for the lists of the page.
/// </summary>
internal static class ListColumns {
    /// <summary>
    /// Notes in <paramref name="faults"/> each column with an element type or with a level of work suitability that
    /// <paramref name="characters"/> lack, and each element type there that the app does not know.
    /// </summary>
    public static void Check(IReadOnlyCollection<CharacterData> characters, ListFaults faults) {
        CheckElements(CharacterColumns.ElementType1, [.. characters.Select(character => character.ElementType1)]);
        CheckElements(CharacterColumns.ElementType2, [.. characters.Select(character => character.ElementType2)]);

        foreach ((int place, string kind) in WorkKinds.All.Index()) {
            CheckColumn(CharacterColumns.WorkSuitabilityOf(kind),
                characters.Count(character => character.WorkSuitabilities[place] is null));
        }

        void CheckElements(string column, string?[] values) {
            CheckColumn(column, values.Count(value => value is null));
            IEnumerable<string> known = [.. ElementType.All.Select(element => element.Name), ElementType.None];

            foreach (string value in values.OfType<string>().Except(known).Order(StringComparer.Ordinal)) {
                faults.Add($"The app does not know the element type '{value}' in the column '{column}'. "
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