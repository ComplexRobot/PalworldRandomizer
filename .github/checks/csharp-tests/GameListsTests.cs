using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the lists of the areas and the characters that the page gets, on the archive with areas of every kind and,
/// for the names, on the archive that passes.
/// </summary>
public sealed class GameListsTests : GameAreaTests {
    /// <summary>The pal that is active at night, the second one in the Paldeck.</summary>
    private const string _nightPal = "MadeUpNightPal";

    /// <summary>The third pal in the Paldeck.</summary>
    private const string _plainPal = "MadeUpPlainPal";

    /// <summary>The fourth pal in the Paldeck.</summary>
    private const string _whale = "KingWhale";

    /// <summary>
    /// The areas come with their keys, their short names and their groups, in the order of the short names without
    /// regard to case.
    /// </summary>
    [Test]
    public void AreasHaveTheOrderOfTheirShortNames() =>
        Assert.That(new GameLists(Game).Areas.Select(area => (area.Key, area.Name, area.Group)), Is.EqualTo([
            ($"Cage:{Cage}", $"Cage:{Cage}", SettingNames.RandomizeCages),
            (DungeonArea, "dungeon", SettingNames.RandomizeDungeons),
            (FieldArea, "green_A", SettingNames.RandomizeField),
            (NamedBossArea, "MadeUpBoss", SettingNames.RandomizeFieldBosses),
            (Egg, "palegg_madeup", SettingNames.RandomizeEggs),
            (PlainArea, "plain", SettingNames.RandomizeField),
            (BossArea, "z_F", SettingNames.RandomizeFieldBosses),
        ]));

    /// <summary>
    /// A number in a short name counts by its value.
    /// </summary>
    [Test]
    public void NumbersInShortNamesCountByTheirValues() {
        Data game = LoadArchive(MadeUpGameFiles.AreasArchive);
        string[] names = ["81_1_b_10", "81_1_B_9", "81_1_b_2_c", "9_b", "81_1_b_2", "81_1_b_010"];
        game.AreaData.Clear();

        foreach (string name in names) {
            string file = $"BP_PalSpawner_Sheets_{name}.uasset";
            game.AreaData[file] = new([], file) { AreaType = AreaType.Pal };
        }

        Assert.That(new GameLists(game).Areas.Select(area => area.Name),
            Is.EqualTo(["9_b", "81_1_b_2", "81_1_b_2_c", "81_1_B_9", "81_1_b_010", "81_1_b_10"]));
    }

    /// <summary>
    /// Every character but the placeholder <c>RowName</c> comes with its group and whether it is a boss: first those of
    /// the Paldeck in its order, then the others in the order of their symbols.
    /// </summary>
    [Test]
    public void CharactersHaveTheOrderOfThePaldeck() =>
        Assert.That(new GameLists(Game).Characters.Select(character =>
            (character.Symbol, character.Group, character.IsBoss)), Is.EqualTo([
                (Pal, SettingNames.SpawnPals, false),
                (_nightPal, SettingNames.SpawnPals, false),
                (_plainPal, SettingNames.SpawnPals, false),
                (_whale, SettingNames.SpawnPals, false),
                ($"BOSS_{_whale}", SettingNames.SpawnAlphas, true),
                ($"BOSS_{Human}", SettingNames.SpawnHumanBosses, true),
                (BossNightPal, SettingNames.SpawnAlphas, true),
                (BossPal, SettingNames.SpawnAlphas, true),
                (Human, SettingNames.SpawnAdditionalSymbols, false),
                ("MadeUpTowerBoss", SettingNames.SpawnTowerHumans, false),
            ]));

    /// <summary>
    /// A variant with the number of another pal and a letter follows that pal in the Paldeck, also when its symbol
    /// comes first.
    /// </summary>
    [Test]
    public void AVariantFollowsItsPal() {
        Data game = LoadArchive(MadeUpGameFiles.AreasArchive);
        (string Pal, int Number, string Suffix)[] places = [(Pal, 2, ""), (_nightPal, 2, "B"), (_plainPal, 10, ""),
            (_whale, 9, "")];

        foreach ((string pal, int number, string suffix) in places) {
            game.PalData[pal].ZukanIndex = number;
            game.PalData[pal].ZukanIndexSuffix = suffix;
        }

        Assert.That(new GameLists(game).Characters.Take(places.Length).Select(character => character.Symbol),
            Is.EqualTo([Pal, _nightPal, _whale, _plainPal]));
    }

    /// <summary>
    /// The names come in every language of the app, null where a character has no usable one, and each text comes once.
    /// </summary>
    [Test]
    public void NamesComeInEveryLanguage() {
        Data game = LoadArchive(MadeUpGameFiles.Archive);
        GameLists lists = new(game);
        Assert.That(lists.Characters.Select(character => character.Symbol), Is.EqualTo([Pal, Human]));
        Assert.That(lists.Names.Keys, Is.EqualTo(GameLanguages.ReadCodes()));
        Assert.That(lists.Texts, Is.Unique);
        Assert.That(NamesIn(lists, "en"), Is.EqualTo(["Made-up Pal", "Made-up Human"]));
        Assert.That(NamesIn(lists, "de"), Is.EqualTo(["Erfundenes Pal", null]));
        Assert.That(NamesIn(lists, "ja"), Is.EqualTo(["架空のパル", "架空の人間"]));
        Assert.That(lists.Names.Keys.Select(language => NamesIn(lists, language)),
            Is.EqualTo(lists.Names.Keys.Select(language =>
                (string?[])[game.NameIn(language, Pal), game.NameIn(language, Human)])));
    }

    /// <summary>
    /// The icon of each character has the name under which the icon store has its file.
    /// </summary>
    [Test]
    public void IconsHaveTheNamesOfTheStore() {
        GameLists lists = new(LoadArchive(MadeUpGameFiles.Archive));
        FileIconStore store = new(Files.PathOf("Icons"));
        Assert.That(lists.Characters[0].Icon, Is.EqualTo(Path.Combine("PalIcon", "T_MadeUpPal.png")));
        Assert.That(lists.Characters.Select(character => character.Icon), Is.All.Matches<string>(store.Exists));
    }

    /// <summary>
    /// A character without an icon in the game data has null in its place, and the others keep theirs.
    /// </summary>
    [Test]
    public void ACharacterWithoutAnIconHasNull() {
        Data game = LoadArchive(MadeUpGameFiles.Archive);
        string icon = game.PalIcon[Pal];
        game.PalIcon.Remove(Human);
        Assert.That(new GameLists(game).Characters.Select(character => (character.Symbol, character.Icon)),
            Is.EqualTo(((string, string?)[])[(Pal, icon), (Human, null)]));
    }

    /// <summary>
    /// The names of all characters of <paramref name="lists"/> in <paramref name="language"/>.
    /// </summary>
    private static string?[] NamesIn(GameLists lists, string language) =>
        [.. lists.Names[language].Select(place => place is int text ? lists.Texts[text] : null)];
}