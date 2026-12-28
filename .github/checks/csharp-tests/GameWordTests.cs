using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Serializer;
using SkiaSharp;

namespace CSharpTests;

/// <summary>
/// Tests of the words and the symbols that the page takes from the game files, also from those of an update that lacks
/// some of them. The functions word_tables, broken_lists and archive_without_list_columns of made_up_game_files.py tell
/// what the archives hold.
/// </summary>
public sealed class GameWordTests : MadeUpGameFileTests {
    /// <summary>The folder of the symbols in the icon store, as the name of an icon has it.</summary>
    private const string _symbolFolder = "Symbol";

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
            Is.EqualTo(ElementType.All.Select(element => element.Name)));
        Assert.That(lists.ElementTypes.Select(element => element.Icon), Is.EqualTo(ElementType.All.Select(element =>
            Path.Combine(_symbolFolder, $"{element.PictureName}.png"))));
        Assert.That(lists.AlphaIcon, Is.EqualTo(Path.Combine(_symbolFolder, "T_icon_enemy_strong.png")));
        Assert.That(lists.ElementTypes.Select(element => element.Icon).Append(lists.AlphaIcon),
            Is.All.Matches<string>(store.Exists));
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
        Assert.That(game.ElementIcons.Index().Where(icon => icon.Item is null)
            .Select(icon => ElementType.All[icon.Index].Name), Is.EqualTo(["Fire", "Water"]));
        Assert.That(game.AlphaIcon, Is.Null);
        AssertFaults(game, $"The row '{WordRows.Alpha}' is missing in: es-ES.",
            $"The table '{GameLanguages.PathIn("de", AssetPaths.WordTable)}' cannot be read. ",
            $"The table '{AssetPaths.WordTable}' cannot be read. ",
            $"The table '{GameLanguages.PathIn("en", AssetPaths.NamePrefixTextTable)}' cannot be read. ",
            "The picture 'Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_01.uasset' cannot be read. ",
            "The picture 'Pal/Content/Pal/Texture/UI/InGame/T_Icon_element_s_02.uasset' cannot be read. ",
            $"The picture '{AssetPaths.AlphaSymbol}' cannot be read. ");
    }

    /// <summary>
    /// Columns that are missing cost only what they hold, and so does an element type that the app does not know.
    /// </summary>
    [Test]
    public void AMissingColumnCostsOnlyWhatItHolds() {
        Data game = LoadArchive("archive_without_list_columns.pak", "mappings_without_list_columns.usmap");
        GameLists.Character pal = new GameLists(game).Characters.Single(character => character.Symbol == Pal);
        Assert.That(pal.Elements, Is.Empty);
        Assert.That(pal.Work, Is.EqualTo(1 << (WorkKinds.All.Count - 1)));
        AssertFaults(game, "The column 'ElementType2' cannot be read. Characters concerned: 2.",
            "The column 'WorkSuitability_Watering' cannot be read. Characters concerned: 2.",
            "The app does not know the element type 'MadeUpNewElement' in the column 'ElementType1'. ");
    }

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
            .. ElementType.All.Zip(words.Elements, (element, word) => (element.Name, word)),
            .. WorkKinds.All.Zip(words.WorkKinds, (kind, word) => (kind, word)),
        ];
        Assert.That(found, Has.Length.EqualTo(8 + ElementType.All.Count + WorkKinds.All.Count));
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