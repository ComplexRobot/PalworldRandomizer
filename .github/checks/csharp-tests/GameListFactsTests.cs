using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of what the page can sort and filter the areas and the characters by, on the archive with areas of every kind.
/// </summary>
public sealed class GameListFactsTests : GameAreaTests {
    /// <summary>The pal that is active at night, which has no element type.</summary>
    private const string _nightPal = "MadeUpNightPal";

    /// <summary>A pal that is not active at night.</summary>
    private const string _plainPal = "MadeUpPlainPal";

    /// <summary>
    /// A character has the places of its element types, none, one or two. The app leaves out one that the mapping file
    /// does not list, and one that stands in both columns comes once.
    /// </summary>
    [TestCase("Fire", "Dragon", new[] { 1, 8 })]
    [TestCase("Dark", "None", new[] { 7 })]
    [TestCase("None", "Normal", new[] { 0 })]
    [TestCase("None", "None", new int[0])]
    [TestCase("Water", "Water", new[] { 2 })]
    [TestCase("Water", "Unknown", new[] { 2 })]
    [TestCase(null, "Leaf", new[] { 3 })]
    public void ACharacterHasItsElementTypes(string? first, string? second, int[] expected) {
        Data game = LoadArchive(Archive);
        game.PalData[Pal].ElementType1 = first;
        game.PalData[Pal].ElementType2 = second;
        Assert.That(In(new(game), Pal).Elements, Is.EqualTo(expected));
    }

    /// <summary>
    /// The element types and the kinds of work suitability of a character come from the columns of the game. The lowest
    /// bit stands for the first kind.
    /// </summary>
    [Test]
    public void TheColumnsGiveElementTypesAndWork() {
        GameLists lists = new(LoadArchive(MadeUpGameFiles.Archive));
        Assert.That(In(lists, Pal).Elements.Select(place => lists.ElementTypes[place].Name),
            Is.EqualTo(["Leaf", "Dragon"]));
        Assert.That(lists.WorkKinds.Index().Where(kind => (In(lists, Pal).Work >> kind.Index & 1) == 1)
            .Select(kind => kind.Item.Name), Is.EqualTo(["Watering", "MonsterFarm"]));
        Assert.That(In(lists, Human).Elements, Is.Empty);
        Assert.That(In(lists, Human).Work, Is.Zero);
    }

    /// <summary>
    /// The column of the game tells whether a character is active at night, and not its element type.
    /// </summary>
    [Test]
    public void TheColumnTellsWhoIsNocturnal() {
        Data game = LoadArchive(Archive);
        game.PalData[_plainPal].ElementType1 = "Dark";
        Assert.That(new GameLists(game).Characters.Where(character => character.IsNocturnal)
            .Select(character => character.Symbol), Is.EquivalentTo([_nightPal, BossNightPal]));
    }

    /// <summary>
    /// A form without a number in the Paldeck has the rarity of the pal of its species, and what belongs to no such pal
    /// keeps its own.
    /// </summary>
    [Test]
    public void AFormHasTheRarityOfItsPal() {
        Data game = LoadArchive(Archive);
        (string Character, int Rarity)[] rarities = [(Pal, 10), (BossPal, 8), (BossNightPal, 7), (Human, 4)];

        foreach ((string character, int rarity) in rarities) {
            game.PalData[character].Rarity = rarity;
        }

        game.PalData[BossPal].Tribe = Pal;
        GameLists lists = new(game);
        Assert.That(rarities.Select(character => In(lists, character.Character).Rarity), Is.EqualTo([10, 10, 7, 4]));
    }

    /// <summary>
    /// A character has a place in the Paldeck by its own number or by that of its species. Without either it has none.
    /// </summary>
    [Test]
    public void ACharacterTellsWhetherItHasAPlace() {
        Data game = LoadArchive(Archive);
        game.PalData[BossPal].Tribe = Pal;
        game.PalData[_plainPal].ZukanIndex = 0;
        GameLists lists = new(game);
        Assert.That(((string[])[Pal, BossPal, _nightPal, _plainPal, BossNightPal, Human])
            .Select(symbol => In(lists, symbol).IsInPalpedia),
            Is.EqualTo([true, true, true, false, false, false]));
    }

    /// <summary>
    /// A boss has a kind when the game has a word for it, whatever the case of its symbol. An alpha, a boss of a raid
    /// and any other boss have none, and neither has the alpha that the game marks as a boss of a tower.
    /// </summary>
    [Test]
    public void ABossHasAKindWithAWord() {
        Data game = LoadArchive(MadeUpGameFiles.GroupsArchive);
        game.PalData["BOSS_KingWhale"].IsTowerBoss = true;
        game.PalData.Add($"{Pal}_Tower", game.PalData[BossPal]);
        game.PalData.Add($"predator_{_nightPal}", game.PalData[BossPal]);
        GameLists lists = new(game);
        Assert.That(lists.Characters.Where(character => character.Kind is not null)
            .Select(character => (character.Symbol, character.Kind, character.IsBoss)), Is.EquivalentTo([
                ($"PREDATOR_{Pal}", "Predator", true),
                ($"PREDATOR_{Pal}_Quest", "Predator", true),
                ($"predator_{_nightPal}", "Predator", true),
                ($"BOSS_{Human}", "HumanBoss", true),
                ("BOSS_MadeUpTowerBoss", "HumanBoss", true),
                ($"GYM_{Pal}", "TowerBoss", true),
                ($"GYM_{Pal}_2", "TowerBoss", true),
                ($"{Pal}_Tower", "TowerBoss", true),
            ]));
        Assert.That(((string[])[BossPal, "BOSS_KingWhale", $"RAID_{Pal}"]).Select(symbol => In(lists, symbol).IsBoss),
            Is.All.True);
    }

    /// <summary>
    /// An area has the levels of all its characters, by day and by night, and none of those between them. An egg has
    /// none.
    /// </summary>
    [Test]
    public void AnAreaHasTheLevelsOfAllItsCharacters() {
        Data game = LoadArchive(Archive);
        SpawnEntry night = game.AreaData[NamedBossArea].SpawnEntries.Last();
        night.NightOnly = true;
        night.SpawnList[0].MinLevel = 38;
        night.SpawnList[0].MaxLevel = 40;
        GameLists lists = new(game);
        Assert.That(((string[])[NamedBossArea, BossArea, $"Cage:{Cage}", Egg])
            .Select(key => AreaIn(lists, key).Levels),
            Is.EqualTo((int[][][])[[[5, 7], [38, 40]], [[5, 7], [9, 11]], [[3, 4]], []]));
    }

    /// <summary>
    /// Levels that overlap or follow each other make one row, in whatever order the spawns stand, and also when a spawn
    /// has its highest level in the place of the lowest.
    /// </summary>
    [Test]
    public void AnAreaHasEachRowOfLevelsOnce() {
        Data game = LoadArchive(Archive);
        (int Min, int Max)[] levels = [(30, 32), (1, 4), (3, 6), (7, 7), (35, 34), (30, 32)];
        game.AreaData[FieldArea].SpawnEntries = [new() {
            SpawnList = [.. levels.Select(level => new SpawnData(Pal) { MinLevel = level.Min, MaxLevel = level.Max })],
        }];
        Assert.That(AreaIn(new(game), FieldArea).Levels, Is.EqualTo((int[][])[[1, 7], [30, 32], [34, 35]]));
    }

    /// <summary>
    /// An area tells each of its characters once, those of the night included, and neither its characters nor its
    /// levels hold the placeholder <c>RowName</c>.
    /// </summary>
    [Test]
    public void AnAreaHasItsCharactersWithoutThePlaceholder() {
        Data game = LoadArchive(Archive);
        SpawnData placeholder = new(UnrealNames.RowName) { MinLevel = 1, MaxLevel = 99 };
        game.AreaData[FieldArea].SpawnEntries[0].SpawnList.Add(placeholder);
        GameLists lists = new(game);
        Assert.That(SymbolsIn(lists, FieldArea), Is.EqualTo([Pal, _nightPal, Human]));
        Assert.That(SymbolsIn(lists, Egg), Is.EqualTo([Pal, _nightPal]));
        Assert.That(AreaIn(lists, FieldArea).Levels, Is.EqualTo((int[][])[[5, 7]]));
    }

    /// <summary>
    /// An area finds a character whose symbol it spells in another case, as the game does for one.
    /// </summary>
    [Test]
    public void AnAreaFindsACharacterInAnotherCase() =>
        Assert.That(SymbolsIn(new(LoadArchive("archive_choices.pak")), "BP_PalSpawner_Sheets_ice_boss.uasset"),
            Is.EquivalentTo(["IceWitch", "BOSS_IceWitch"]));

    /// <summary>
    /// The character with the <paramref name="symbol"/> in <paramref name="lists"/>.
    /// </summary>
    private static GameLists.Character In(GameLists lists, string symbol) =>
        lists.Characters.Single(character => character.Symbol == symbol);

    /// <summary>
    /// The area with the <paramref name="key"/> in <paramref name="lists"/>.
    /// </summary>
    private static GameLists.Area AreaIn(GameLists lists, string key) => lists.Areas.Single(area => area.Key == key);

    /// <summary>
    /// The symbols of the characters of the area with the <paramref name="key"/> in <paramref name="lists"/>.
    /// </summary>
    private static IEnumerable<string> SymbolsIn(GameLists lists, string key) =>
        AreaIn(lists, key).Characters.Select(place => lists.Characters[place].Symbol);
}