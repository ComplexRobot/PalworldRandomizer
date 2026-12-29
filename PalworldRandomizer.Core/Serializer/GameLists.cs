using System.Text.RegularExpressions;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// The areas and the characters of a loaded game, as the page gets them once with the end of a loading.
/// ReadGameLists.ts of the page reads the JSON text of this object. Most characters share their name with another one,
/// and many languages share theirs, so the object holds each name once and refers to it by its place. The page stands
/// still while it reads the text, so whatever makes the text shorter helps.
/// </summary>
public sealed partial class GameLists {
    /// <summary>The digits to which <see cref="SortKey"/> fills up a number.</summary>
    private const int _numberLength = 10;

    /// <summary>
    /// Every area in the order of the short names, in which a number counts by its value and case does not matter.
    /// </summary>
    public IReadOnlyList<Area> Areas { get; }

    /// <summary>
    /// Every character in the order of the Palpedia, in which a form without a number of its own has the place of its
    /// pal. Characters with the same place, and after all others those without one, have the order of their symbols, in
    /// which a number counts by its value and case does not matter.
    /// </summary>
    public IReadOnlyList<Character> Characters { get; }

    /// <summary>Every name that a character has in any language, each once.</summary>
    public IReadOnlyList<string> Texts { get; }

    /// <summary>The codes of the languages of the app, in the order of each of <see cref="Names"/>.</summary>
    public IReadOnlyList<string> Languages { get; }

    /// <summary>
    /// Every combination of names that a character has, each once: for each of <see cref="Languages"/> the place of the
    /// name in <see cref="Texts"/>, or null without a usable name. A form shares the combination of its pal.
    /// </summary>
    public IReadOnlyList<IReadOnlyList<int?>> Names { get; }

    /// <summary>Every element type, to whose places the characters and the words refer.</summary>
    public IReadOnlyList<PicturedValue> ElementTypes { get; }

    /// <summary>Every kind of work suitability, to whose places the characters and the words refer.</summary>
    public IReadOnlyList<PicturedValue> WorkKinds { get; }

    /// <summary>
    /// The name under which the icon store has the game's symbol for an alpha, or null when it has none.
    /// </summary>
    public string? AlphaIcon { get; }

    /// <summary>
    /// The name under which the icon store has the game's symbol for the night, or null when it has none.
    /// </summary>
    public string? NightIcon { get; }

    /// <summary>The words of the game that the page shows, by the code of the language.</summary>
    public IReadOnlyDictionary<string, GameWords> Words { get; }

    /// <summary>
    /// Lists the areas and the characters of <paramref name="data"/>, without the placeholder <c>RowName</c>.
    /// </summary>
    public GameLists(Data data) {
        IReadOnlyDictionary<string, string> groups = new MemberGroups(data).CharacterGroups;
        (string Symbol, CharacterData Row, CharacterData? Numbered)[] rows = [.. data.PalData
            .Where(character => character.Key != UnrealNames.RowName)
            .Select(character => (Symbol: character.Key, Row: character.Value,
                Numbered: NumberedRow(data, character.Value)))
            .OrderBy(character => character.Numbered?.ZukanIndex ?? int.MaxValue)
            .ThenBy(character => character.Numbered?.ZukanIndexSuffix, StringComparer.OrdinalIgnoreCase)
            .ThenBy(character => SortKey(character.Symbol), StringComparer.OrdinalIgnoreCase)];
        Languages = [.. data.Names.Keys];
        string?[][] names = [.. rows.Select(character => Languages
            .Select(language => data.NameIn(language, character.Symbol)).ToArray())];
        Texts = [.. names.SelectMany(texts => texts).OfType<string>().Distinct()];
        Dictionary<string, int> textPlaces = PlacesOf(Texts);
        IReadOnlyList<int?>[] nameLists = [.. names.Select(texts => (IReadOnlyList<int?>)
            [.. texts.Select(text => text is null ? (int?)null : textPlaces[text])])];
        Names = [.. nameLists.DistinctBy(NamesKey)];
        Dictionary<string, int> namePlaces = PlacesOf(Names.Select(NamesKey));
        Characters = [.. rows.Zip(nameLists, (character, places) => new Character(character.Symbol,
            groups[character.Symbol], character.Row.IsBoss, KindOf(data, character.Symbol, character.Row)?.ToString(),
            data.PalIcon.GetValueOrDefault(character.Symbol), ElementsOf(data, character.Row),
            character.Row.Nocturnal, (character.Numbered ?? character.Row).Rarity, WorkOf(data, character.Row),
            character.Numbered is not null, namePlaces[NamesKey(places)]))];
        Dictionary<string, int> characterPlaces = PlacesOf(Characters.Select(character => character.Symbol),
            StringComparer.OrdinalIgnoreCase);
        Areas = [.. data.AreaData
            .Select(area => AreaOf(area.Key, area.Value, characterPlaces))
            .OrderBy(area => SortKey(area.Name), StringComparer.OrdinalIgnoreCase)
            .ThenBy(area => area.Key, StringComparer.Ordinal)];
        ElementTypes = Pictured(data.ElementTypes, data.ElementIcons);
        WorkKinds = Pictured(data.WorkKinds, data.WorkIcons);
        AlphaIcon = data.AlphaIcon;
        NightIcon = data.NightIcon;
        Words = data.Words;

        static string NamesKey(IReadOnlyList<int?> places) => string.Join(' ', places);

        static IReadOnlyList<PicturedValue> Pictured(IReadOnlyList<string> names, IReadOnlyList<string?> icons) =>
            [.. names.Zip(icons, (name, icon) => new PicturedValue(name, icon))];
    }

    /// <summary>
    /// The place of each of <paramref name="items"/>, by the item as the <paramref name="comparer"/> compares it, or
    /// with regard to case without one.
    /// </summary>
    private static Dictionary<string, int> PlacesOf(IEnumerable<string> items, StringComparer? comparer = null) =>
        items.Index().ToDictionary(item => item.Item, item => item.Index, comparer);

    /// <summary>
    /// The area with the <paramref name="key"/> and the <paramref name="data"/>. It gets the levels of all
    /// its spawns, by day and by night, and not the averages that <see cref="AreaData"/> holds. Its characters have the
    /// places in <paramref name="characterPlaces"/>, each once and in ascending order.
    /// </summary>
    private static Area AreaOf(string key, AreaData data, Dictionary<string, int> characterPlaces) {
        List<SpawnData> spawns = [.. data.SpawnEntries.SelectMany(entry => entry.SpawnList)
            .Where(spawn => characterPlaces.ContainsKey(spawn.Name))];
        return new(key, data.SimpleName, MemberGroups.GroupOf(data), data.IsEgg ? [] : LevelsOf(spawns),
            [.. spawns.Select(spawn => characterPlaces[spawn.Name]).Distinct().Order()]);
    }

    /// <summary>
    /// The levels that <paramref name="spawns"/> can have, as <see cref="Area.Levels"/> holds them. In the game, some
    /// spawns have their highest level in the place of the lowest. The levels of an unbroken row are as far from each
    /// other as their places among all levels, so all of them have the same difference to their place.
    /// </summary>
    private static IReadOnlyList<IReadOnlyList<int>> LevelsOf(IEnumerable<SpawnData> spawns) =>
        [.. spawns.SelectMany(spawn => Enumerable.Range(Math.Min(spawn.MinLevel, spawn.MaxLevel),
                Math.Abs(spawn.MaxLevel - spawn.MinLevel) + 1))
            .Distinct().Order().Index().GroupBy(level => level.Item - level.Index, level => level.Item)
            .Select(row => (IReadOnlyList<int>)[row.First(), row.Last()])];

    /// <summary>
    /// The kind of the boss with that <paramref name="symbol"/> and <paramref name="row"/>, or null for a boss without
    /// a word of its own in the game and for a character that is no boss. The symbol decides, because
    /// <c>IsTowerBoss</c> is also true for <c>BOSS_KingWhale</c>, which is no boss of a tower.
    /// </summary>
    private static CharacterKind? KindOf(Data data, string symbol, CharacterData row) {
        return !row.IsBoss ? null
            : HasPrefix(NameAffixes.PredatorPrefix) ? CharacterKind.Predator
            : data.HumanBossNames.Contains(symbol) ? CharacterKind.HumanBoss
            : HasPrefix(NameAffixes.TowerBossPrefix)
                || symbol.EndsWith(NameAffixes.TowerSuffix, StringComparison.OrdinalIgnoreCase)
                ? CharacterKind.TowerBoss
            : null;

        bool HasPrefix(string prefix) => symbol.StartsWith(prefix, StringComparison.OrdinalIgnoreCase);
    }

    /// <summary>
    /// The places in <see cref="Data.ElementTypes"/> of the element types of the character with that
    /// <paramref name="row"/>, each once. A value that is no element type of the game is left out.
    /// </summary>
    private static IReadOnlyList<int> ElementsOf(Data data, CharacterData row) =>
        [.. ((string?[])[row.ElementType1, row.ElementType2]).Distinct().SelectMany(value => data.ElementTypes.Index()
            .Where(element => element.Item == value).Select(element => element.Index))];

    /// <summary>
    /// The kinds of work suitability of the character with that <paramref name="row"/>, as a number with the bit of the
    /// place of each in <see cref="Data.WorkKinds"/>. That keeps the lists short, because most characters have several.
    /// The page reads such a number exactly for up to 53 kinds.
    /// </summary>
    private static long WorkOf(Data data, CharacterData row) =>
        data.WorkKinds.Index().Where(kind => row.WorkSuitabilities.GetValueOrDefault(kind.Item) > 0)
            .Sum(kind => 1L << kind.Index);

    /// <summary>
    /// The row whose number in the Palpedia gives <paramref name="character"/> its place: its own, or else that of its
    /// species in <see cref="CharacterData.Tribe"/>. Null when neither has a number.
    /// </summary>
    private static CharacterData? NumberedRow(Data data, CharacterData character) {
        CharacterData? row = character.ZukanIndex > 0 || character.Tribe is null
            ? character
            : data.PalData.GetValueOrDefault(character.Tribe);
        return row?.ZukanIndex > 0 ? row : null;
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
    /// <param name="Levels">
    /// The levels that a character can have there, as the lowest and the highest of each unbroken row of levels, in
    /// ascending order. An egg, which has no level, and an area without a character have none.
    /// </param>
    /// <param name="Characters">
    /// The places in <see cref="Characters"/> of those that spawn there in the original game, in ascending order.
    /// </param>
    public sealed record Area(string Key, string Name, string Group, IReadOnlyList<IReadOnlyList<int>> Levels,
        IReadOnlyList<int> Characters);

    /// <summary>
    /// A character of the game.
    /// </summary>
    /// <param name="Symbol">The name of its row in the game files.</param>
    /// <param name="Group">The name of the setting that switches the character.</param>
    /// <param name="IsBoss">Whether the game data calls it a boss, for which the word of the game is alpha.</param>
    /// <param name="Kind">
    /// The name of its <see cref="CharacterKind"/>, or null when the game has no word for its kind.
    /// </param>
    /// <param name="Icon">The name under which the icon store has its icon, or null when it has none.</param>
    /// <param name="Elements">The places of its element types in <see cref="ElementTypes"/>, at most two.</param>
    /// <param name="IsNocturnal">Whether it is active at night.</param>
    /// <param name="Rarity">
    /// The rarity of the pal whose place in the Palpedia it has, or its own when it has no such place, because a boss
    /// form has another number than its pal.
    /// </param>
    /// <param name="Work">
    /// Its kinds of work suitability, as a number in which the lowest bit stands for the first of
    /// <see cref="WorkKinds"/>.
    /// </param>
    /// <param name="IsInPalpedia">
    /// Whether it has a place in the Palpedia, by its own number or by that of its pal.
    /// </param>
    /// <param name="Names">The place of its names in <see cref="GameLists.Names"/>.</param>
    public sealed record Character(string Symbol, string Group, bool IsBoss, string? Kind, string? Icon,
        IReadOnlyList<int> Elements, bool IsNocturnal, int Rarity, long Work, bool IsInPalpedia, int Names);

    /// <summary>
    /// An element type or a kind of work suitability of the game.
    /// </summary>
    /// <param name="Name">Its name in the game data.</param>
    /// <param name="Icon">The name under which the icon store has its picture, or null when it has none.</param>
    public sealed record PicturedValue(string Name, string? Icon);
}