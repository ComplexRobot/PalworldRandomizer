using System.Text.RegularExpressions;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// The areas and the characters of a loaded game, as the page gets them once with the end of a loading.
/// ReadGameLists.ts of the page reads the JSON text of this object. Most characters share their name with another one,
/// and many languages share theirs, so the object holds each name once and refers to it by its place.
/// </summary>
public sealed partial class GameLists {
    /// <summary>The digits to which <see cref="SortKey"/> fills up a number.</summary>
    private const int _numberLength = 10;

    /// <summary>
    /// Every area in the order of the short names, in which a number counts by its value and case does not matter.
    /// </summary>
    public IReadOnlyList<Area> Areas { get; }

    /// <summary>
    /// Every character: first those with a number in the Paldeck, in its order, and then the others in the order of
    /// their symbols, in which a number counts by its value and case does not matter.
    /// </summary>
    public IReadOnlyList<Character> Characters { get; }

    /// <summary>Every name that a character has in any language, each once.</summary>
    public IReadOnlyList<string> Texts { get; }

    /// <summary>
    /// The names in each language, by the code of the language: for each of <see cref="Characters"/> in their order,
    /// the place of its name in <see cref="Texts"/>, or null when it has no usable name.
    /// </summary>
    public IReadOnlyDictionary<string, IReadOnlyList<int?>> Names { get; }

    /// <summary>
    /// Lists the areas and the characters of <paramref name="data"/>, without the placeholder <c>RowName</c>.
    /// </summary>
    public GameLists(Data data) {
        Areas = [.. data.AreaData
            .Select(area => new Area(area.Key, area.Value.SimpleName, MemberGroups.GroupOf(area.Value)))
            .OrderBy(area => SortKey(area.Name), StringComparer.OrdinalIgnoreCase)
            .ThenBy(area => area.Key, StringComparer.Ordinal)];
        IReadOnlyDictionary<string, string> groups = new MemberGroups(data).CharacterGroups;
        Characters = [.. data.PalData
            .Where(character => character.Key != UnrealNames.RowName)
            .OrderBy(character => character.Value.ZukanIndex > 0 ? character.Value.ZukanIndex : int.MaxValue)
            .ThenBy(character => character.Value.ZukanIndex > 0 ? character.Value.ZukanIndexSuffix : null,
                StringComparer.OrdinalIgnoreCase)
            .ThenBy(character => SortKey(character.Key), StringComparer.OrdinalIgnoreCase)
            .Select(character => new Character(character.Key, groups[character.Key], character.Value.IsBoss,
                data.PalIcon.GetValueOrDefault(character.Key)))];
        var names = data.Names.Keys.ToDictionary(language => language,
            language => Characters.Select(character => data.NameIn(language, character.Symbol)).ToList());
        Texts = [.. names.Values.SelectMany(texts => texts).OfType<string>().Distinct()];
        var places = Texts.Index().ToDictionary(text => text.Item, text => text.Index);
        Names = names.ToDictionary(language => language.Key, language => (IReadOnlyList<int?>)
            [.. language.Value.Select(name => name is null ? (int?)null : places[name])]);
    }

    /// <summary>
    /// <paramref name="name"/> with zeros before each number, so that a comparison of the characters sorts the numbers
    /// by their values. .NET itself compares numbers only with the data of the languages, which the browser app lacks.
    /// </summary>
    private static string SortKey(string name) =>
        NumberRegex().Replace(name, number => number.Value.PadLeft(_numberLength, '0'));

    /// <summary>Matches each number in a name.</summary>
    [GeneratedRegex("[0-9]+")]
    private static partial Regex NumberRegex();

    /// <summary>
    /// An area of the game.
    /// </summary>
    /// <param name="Key">The key of the area in <see cref="Data.AreaData"/>.</param>
    /// <param name="Name">The short name that the app shows.</param>
    /// <param name="Group">The name of the setting that switches the area.</param>
    public sealed record Area(string Key, string Name, string Group);

    /// <summary>
    /// A character of the game.
    /// </summary>
    /// <param name="Symbol">The name of its row in the game files.</param>
    /// <param name="Group">The name of the setting that switches the character.</param>
    /// <param name="IsBoss">Whether the game data calls it a boss.</param>
    /// <param name="Icon">The name under which the icon store has its icon, or null when it has none.</param>
    public sealed record Character(string Symbol, string Group, bool IsBoss, string? Icon);
}