using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Serializer;
using SkiaSharp;

namespace CSharpTests;

/// <summary>
/// Tests of the words and the symbols that the page takes from the game files, also from those of an update that lacks
/// some of them or has more. The functions word_tables, broken_lists, archive_without_list_columns and
/// new_values_archive of made_up_game_files.py tell what the archives hold.
/// </summary>
public sealed class GameWordTests : MadeUpGameFileTests {
    /// <summary>The folder of the symbols in the icon store, as the name of an icon has it.</summary>
    private const string _symbolFolder = "Symbol";

    /// <summary>The element type that the mapping files list and the app does not know.</summary>
    private const string _newElement = "MadeUpNewElement";

    /// <summary>The kind of work suitability that the app does not know.</summary>
    private const string _newWork = "MadeUpNewWork";

    /// <summary>The Pal with <see cref="_newElement"/> and <see cref="_newWork"/>.</summary>
    private const string _newPal = "MadeUpNewPal";

    /// <summary>The name in the icon store of the picture of each known element type.</summary>
    private static readonly IEnumerable<string> _knownPictures = [.. KnownElementTypes.All.Index()
        .Select(element => Path.Combine(_symbolFolder, $"T_Icon_element_s_0{element.Index}.png"))];

    /// <summary>
    /// The words come in every language of the app. English stands in for a language that the game lacks and for a
    /// placeholder, and a word that is a placeholder in English too is null.
    /// </summary>
    [Test]
    public void EachLanguageHasItsWords() {
        IReadOnlyDictionary<string, GameWords> words = LoadArchive(MadeUpGameFiles.Archive).Words;
        Assert.That(words.Keys, Is.EqualTo(GameLanguages.ReadCodes()));
        AssertWords(words["en"], "en", ("Level", null));
        AssertWords(words["ja"], "ja");
        AssertWords(words["es-ES"], "es");
        AssertWords(words["es-419"], "es-MX");
        AssertWords(words["de"], "de", ("Level", null), ("TowerBoss", "Made-up TowerBoss in en"));
        AssertWords(words["nl"], "en", ("Level", null));
    }

    /// <summary>
    /// The lists hand on the words, and the names under which the icon store has the symbols.
    /// </summary>
    [Test]
    public void TheListsHaveWordsAndSymbols() {
        Data game = LoadArchive(MadeUpGameFiles.Archive);
        GameLists lists = new(game);
        FileIconStore store = new(Files.PathOf("Icons"));
        Assert.That(lists.Words, Is.SameAs(game.Words));
        Assert.That(lists.ElementTypes.Select(element => element.Name),
            Is.EqualTo([.. KnownElementTypes.All, _newElement]));
        Assert.That(lists.ElementTypes.Select(element => element.Icon), Is.EqualTo([.. _knownPictures, null]));
        Assert.That(lists.WorkKinds, Is.EqualTo(KnownWorkKinds.All));
        Assert.That(lists.AlphaIcon, Is.EqualTo(Path.Combine(_symbolFolder, "T_icon_enemy_strong.png")));
        Assert.That(_knownPictures.Append(lists.AlphaIcon), Is.All.Matches<string>(store.Exists));
    }

    /// <summary>
    /// The symbol for an alpha loses its empty edge, and the picture of an element type keeps its size.
    /// </summary>
    [Test]
    public void OnlyTheSymbolForAnAlphaIsCut() {
        Data game = LoadArchive(MadeUpGameFiles.Archive);
        Assert.That(SizeOf(game.AlphaIcon!), Is.EqualTo(new SKSizeI(4, 4)));
        Assert.That(SizeOf(game.ElementIcons[0]!), Is.EqualTo(new SKSizeI(8, 8)));
    }

    /// <summary>
    /// Tables, rows and pictures that are missing or damaged cost only what they hold. The loading ends well, and one
    /// text for the error log names each of them.
    /// </summary>
    [Test]
    public void ADamagedPartCostsOnlyWhatItHolds() {
        Data game = LoadArchive("archive_broken_lists.pak");
        AssertWords(game.Words["en"], "en", ("Level", null), ("Predator", null));
        AssertWords(game.Words["ja"], "en", ("Level", null), ("Predator", "Made-up Predator in ja"));
        AssertWords(game.Words["de"], "en", ("Level", null), ("Predator", "Made-up Predator in de"));
        AssertWords(game.Words["es-ES"], "es", ("Alpha", "Made-up Alpha in en"));
        Assert.That(game.ElementTypes.Zip(game.ElementIcons).Where(element => element.Second is null)
            .Select(element => element.First), Is.EqualTo(["Fire", "Water", "Ice", _newElement]));
        Assert.That(game.AlphaIcon, Is.Null);
        AssertFaults(game, $"The row '{WordRows.Alpha}' is missing in: es-ES.",
            $"The table '{GameLanguages.PathIn("de", AssetPaths.WordTable)}' cannot be read. ",
            $"The table '{AssetPaths.WordTable}' cannot be read. ",
            $"The table '{GameLanguages.PathIn("en", AssetPaths.NamePrefixTextTable)}' cannot be read. ",
            $"'{AssetPaths.ElementWidget}' has no picture for the element type 'Ice'.",
            "The picture 'Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_01.uasset' cannot be read. ",
            "The picture 'Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_02.uasset' cannot be read. ",
            $"The picture '{AssetPaths.AlphaSymbol}' cannot be read. ");
    }

    /// <summary>
    /// Without the widget that leads to the pictures of the element types, only these are missing, and the text for the
    /// error log tells it once.
    /// </summary>
    [Test]
    public void AMissingWidgetCostsOnlyThePictures() {
        Data game = LoadArchive("archive_without_element_widget.pak");
        Assert.That(game.ElementTypes, Is.EqualTo([.. KnownElementTypes.All, _newElement]));
        Assert.That(game.ElementIcons, Has.Count.EqualTo(game.ElementTypes.Count).And.All.Null);
        AssertFaults(game, $"The pictures of the element types in '{AssetPaths.ElementWidget}' cannot be read. ");
    }

    /// <summary>
    /// Columns that are missing cost only what they hold, and so does an element type that the mapping file does not
    /// list. The other kinds of work suitability stay in the order of the game.
    /// </summary>
    [Test]
    public void AMissingColumnCostsOnlyWhatItHolds() {
        Data game = LoadArchive("archive_without_list_columns.pak", "mappings_without_list_columns.usmap");
        GameLists lists = new(game);
        GameLists.Character pal = lists.Characters.Single(character => character.Symbol == Pal);
        Assert.That(pal.Elements, Is.Empty);
        Assert.That(lists.WorkKinds, Is.EqualTo(KnownWorkKinds.All.Where(kind => kind != "Watering")));
        Assert.That(WorkOf(lists, pal), Is.EqualTo(["MonsterFarm"]));
        AssertFaults(game, "The column 'ElementType2' cannot be read. Characters concerned: 2.",
            "The column 'WorkSuitability_Watering' cannot be read. Characters concerned: 2.",
            "The mapping file does not list the element type '10' in the column 'ElementType1'. ");
    }

    /// <summary>
    /// An element type and a kind of work suitability that an update of the game adds reach the page with their words,
    /// English where a language has none, and the type with its picture. The error log says nothing about them.
    /// </summary>
    [Test]
    public void NewValuesComeWithTheirWordsAndPicture() {
        Data game = LoadArchive("archive_new_values.pak", "mappings_new_values.usmap");
        GameLists lists = new(game);
        AssertNewValues(lists);
        AssertNewWords(lists, "de", "de");
        AssertNewWords(lists, "ja", "ja");
        AssertNewWords(lists, "es-ES", "en");
        Assert.That(lists.ElementTypes[^1].Icon, Is.EqualTo(Path.Combine(_symbolFolder, $"T_{_newElement}.png")));
        Assert.That(SizeOf(lists.ElementTypes[^1].Icon!), Is.EqualTo(new SKSizeI(8, 8)));
        Assert.That(game.FaultText, Is.Null);
    }

    /// <summary>
    /// New values without words and without a picture reach the page by their names in the game data, and the error log
    /// says nothing about that either.
    /// </summary>
    [Test]
    public void NewValuesNeedNoWordsAndNoPicture() {
        Data game = LoadArchive("archive_new_values_without_words.pak", "mappings_new_values.usmap");
        GameLists lists = new(game);
        AssertNewValues(lists);
        Assert.That(lists.Words.Values.Select(words => words.Elements[^1] ?? words.WorkKinds[^1]), Is.All.Null);
        Assert.That(lists.ElementTypes[^1].Icon, Is.Null);
        Assert.That(game.FaultText, Is.Null);
    }

    /// <summary>
    /// Asserts that the new element type and the new kind of work suitability stand last in the
    /// <paramref name="lists"/>, and that only the new Pal has them.
    /// </summary>
    private static void AssertNewValues(GameLists lists) {
        Assert.That(lists.ElementTypes.Select(element => element.Name),
            Is.EqualTo([.. KnownElementTypes.All, _newElement]));
        Assert.That(lists.WorkKinds, Is.EqualTo([.. KnownWorkKinds.All, _newWork]));
        GameLists.Character pal = lists.Characters.Single(character => character.Symbol == _newPal);
        Assert.That(pal.Elements.Select(place => lists.ElementTypes[place].Name), Is.EqualTo([_newElement, "Fire"]));
        Assert.That(WorkOf(lists, pal), Is.EqualTo(["Watering", _newWork]));
        Assert.That(lists.Characters.Where(character => WorkOf(lists, character).Contains(_newWork)),
            Is.EqualTo([pal]));
    }

    /// <summary>
    /// Asserts that the words of the new values in the language with that <paramref name="code"/> are those of the
    /// folder of a <paramref name="language"/>.
    /// </summary>
    private static void AssertNewWords(GameLists lists, string code, string language) =>
        Assert.That((lists.Words[code].Elements[^1], lists.Words[code].WorkKinds[^1]),
            Is.EqualTo(($"Made-up {_newElement} in {language}", $"Made-up {_newWork} in {language}")));

    /// <summary>
    /// The names of the kinds of work suitability of the <paramref name="character"/>.
    /// </summary>
    private static IEnumerable<string> WorkOf(GameLists lists, GameLists.Character character) =>
        lists.WorkKinds.Index().Where(kind => (character.Work >> kind.Index & 1) == 1).Select(kind => kind.Item);

    /// <summary>
    /// The size of the picture that the icon store has under the <paramref name="name"/>.
    /// </summary>
    private SKSizeI SizeOf(string name) {
        using var codec = SKCodec.Create(Files.PathOf(Path.Combine("Icons", name)));
        return codec.Info.Size;
    }

    /// <summary>
    /// Asserts that each of <paramref name="words"/> is the made-up one of the folder of a <paramref name="language"/>,
    /// or that of <paramref name="changes"/> under its name.
    /// </summary>
    private static void AssertWords(GameWords words, string language, params (string Name, string? Word)[] changes) {
        var changed = changes.ToDictionary(change => change.Name, change => change.Word);
        (string Name, string? Word)[] found = [
            (nameof(words.Alpha), words.Alpha), (nameof(words.Predator), words.Predator),
            (nameof(words.HumanBoss), words.HumanBoss), (nameof(words.TowerBoss), words.TowerBoss),
            (nameof(words.Element), words.Element), (nameof(words.WorkSuitability), words.WorkSuitability),
            (nameof(words.Level), words.Level), (nameof(words.PalpediaNumber), words.PalpediaNumber),
            .. KnownElementTypes.All.Zip(words.Elements, (element, word) => (element, word)),
            .. KnownWorkKinds.All.Zip(words.WorkKinds, (kind, word) => (kind, word)),
        ];
        Assert.That(found, Has.Length.EqualTo(8 + KnownElementTypes.All.Count + KnownWorkKinds.All.Count));
        Assert.That(found, Is.EqualTo(found.Select(word => (word.Name,
            changed.TryGetValue(word.Name, out string? other) ? other : $"Made-up {word.Name} in {language}"))));
    }

    /// <summary>
    /// Asserts that the text for the error log of <paramref name="game"/> has one line for each of
    /// <paramref name="starts"/>, which begins with it, after its first line.
    /// </summary>
    private static void AssertFaults(Data game, params string[] starts) {
        string[] lines = [.. game.FaultText!.Split('\n')];
        Assert.That(lines[0], Is.EqualTo(
            "Words, symbols or columns for the lists are missing in the game files or cannot be read."));
        Assert.That(starts.Select(start => lines[1..].Count(line => line.StartsWith(start, StringComparison.Ordinal))),
            Is.All.EqualTo(1));
    }
}