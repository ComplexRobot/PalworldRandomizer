using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace CSharpTests;

/// <summary>
/// Tests of the groups of the areas and the characters, and of a generation that turns only some of them on.
/// </summary>
public sealed class MemberGroupsTests : GameAreaTests {
    /// <summary>The normal form of the tower boss, which the game data calls no boss.</summary>
    private const string _normalTowerPal = $"GYM_{Pal}_Otomo";

    /// <inheritdoc/>
    protected override string Archive => MadeUpGameFiles.GroupsArchive;

    /// <summary>
    /// Each group of areas holds the areas with these keys, and a generation with only this group on changes no others.
    /// The area with spawn points all over the map also has a single pal, and one area with a single pal lies in a
    /// dungeon.
    /// </summary>
    [TestCase(SettingNames.RandomizeAllArea, "BP_PalSpawner_Sheets_allarea.uasset")]
    [TestCase(SettingNames.RandomizeSingleSpawns, "BP_PalSpawner_Sheets_solo.uasset",
        "BP_PalSpawner_Sheets_dungeon_solo.uasset")]
    [TestCase(SettingNames.RandomizeField, FieldArea, PlainArea)]
    [TestCase(SettingNames.RandomizeDungeons, DungeonArea)]
    [TestCase(SettingNames.RandomizeFieldBosses, BossArea, NamedBossArea)]
    [TestCase(SettingNames.RandomizeDungeonBosses, "BP_PalSpawner_Sheets_dungeon_boss.uasset")]
    [TestCase(SettingNames.RandomizeCages, $"Cage:{Cage}")]
    [TestCase(SettingNames.RandomizeEggs, Egg)]
    public void AGroupHoldsItsAreas(string group, params string[] keys) {
        Assert.That(Game.AreaData.Where(area => MemberGroups.GroupOf(area.Value) == group).Select(area => area.Key),
            Is.EquivalentTo(keys));
        List<AreaData> areas = Generate(OnlyOn(group, Game.AreaData.Values.Select(MemberGroups.GroupOf)));
        Assert.That(areas.Where(area => area.Modified).Select(area => area.Filename),
            Is.EquivalentTo(keys.Select(key => Game.AreaData[key].Filename)));
    }

    /// <summary>
    /// Each group of characters holds these characters in this order, and a generation with only this group on spawns
    /// no others. <c>BOSS_MadeUpTowerBoss</c> also has the ending of the humans of the tower bosses.
    /// </summary>
    [TestCase(SettingNames.SpawnPals, Pal, "MadeUpNightPal", "MadeUpPlainPal", "KingWhale")]
    [TestCase(SettingNames.SpawnAlphas, BossPal, BossNightPal, "BOSS_KingWhale")]
    [TestCase(SettingNames.SpawnTerraria, "YakushimaMadeUp")]
    [TestCase(SettingNames.SpawnTerrariaBosses, "BOSS_YakushimaMadeUp")]
    [TestCase(SettingNames.SpawnTowerBosses, $"GYM_{Pal}", _normalTowerPal)]
    [TestCase(SettingNames.SpawnRaidBosses, $"RAID_{Pal}", CharacterNames.WorldTreeDragon)]
    [TestCase(SettingNames.SpawnPredators, $"PREDATOR_{Pal}")]
    [TestCase(SettingNames.SpawnHumanBosses, $"BOSS_{Human}", "BOSS_MadeUpTowerBoss")]
    [TestCase(SettingNames.SpawnTowerHumans, "MadeUpTowerBoss", "SnowBoss")]
    [TestCase(SettingNames.SpawnPolicePals, $"POLICE_{Pal}")]
    [TestCase(SettingNames.SpawnHumans, "Hunter_Bat")]
    [TestCase(SettingNames.SpawnPolice, "Police_Rifle")]
    [TestCase(SettingNames.SpawnGuards, "Guard_Rifle")]
    [TestCase(SettingNames.SpawnTraders, "SalesPerson")]
    [TestCase(SettingNames.SpawnPalTraders, "PalDealer")]
    [TestCase(SettingNames.SpawnSpecial, "PalPassive_Doctor")]
    [TestCase(SettingNames.SpawnUselessHumans, "Female_Presenter01")]
    [TestCase(SettingNames.SpawnVillagers, "MobuVillager")]
    public void AGroupHoldsItsCharacters(string group, params string[] characters) {
        MemberGroups groups = new(Game);
        AssertHolds(groups, group, characters);
        IEnumerable<string> switches =
            groups.CharacterGroups.Values.Where(name => name != SettingNames.SpawnAdditionalSymbols);
        Assert.That(SpawnedCharacters(Generate(OnlyOn(group, switches))), Is.Not.Empty.And.SubsetOf(characters));
    }

    /// <summary>
    /// The normal form of a tower boss spawns in the overworld and in no boss area.
    /// </summary>
    [Test]
    public void TheNormalFormOfATowerBossIsANormalSpawn() {
        List<AreaData> areas =
            Generate(OnlyOn(SettingNames.SpawnTowerBosses, new MemberGroups(Game).CharacterGroups.Values));
        Assert.That(Characters(Named(areas, FieldArea)), Has.Member(_normalTowerPal));
        Assert.That(Characters(Named(areas, BossArea)), Has.Member($"GYM_{Pal}").And.No.Member(_normalTowerPal));
    }

    /// <summary>
    /// Additional Symbols holds every character that no other group holds, and a generation with every other group on
    /// spawns none of them.
    /// </summary>
    [Test]
    public void AdditionalSymbolsHoldsTheOtherCharacters() {
        string[] characters = ["BOSS_MadeUpUnlistedPal", $"GYM_{Pal}_2", $"RAID_{Pal}_2", $"PREDATOR_{Pal}_Quest",
            "BOSS_KingWhale_otomo", "MadeUpUnlistedPal", $"SUMMON_{Pal}", $"{Pal}_Oilrig", $"{Pal}_Quest", Human,
            "Visitor_Recruiter"];
        AssertHolds(new(Game), SettingNames.SpawnAdditionalSymbols, characters);
        Assert.That(SpawnedCharacters(Generate()).Intersect(characters), Is.Empty);
    }

    /// <summary>
    /// Every character has a group, and the placeholder <c>RowName</c> has none.
    /// </summary>
    [Test]
    public void EveryCharacterHasAGroup() => Assert.That(new MemberGroups(Game).CharacterGroups.Keys,
        Is.EquivalentTo(Game.PalData.Keys.Where(name => name != UnrealNames.RowName)));

    /// <summary>
    /// Asserts that <paramref name="group"/> holds <paramref name="characters"/> in this order, and that each of them
    /// and no other has it as its group.
    /// </summary>
    private static void AssertHolds(MemberGroups groups, string group, string[] characters) {
        Assert.That(groups.CharactersOf(group), Is.EqualTo(characters));
        Assert.That(groups.CharacterGroups.Where(pair => pair.Value == group).Select(pair => pair.Key),
            Is.EquivalentTo(characters));
    }

    /// <summary>
    /// The changes of the settings that turn <paramref name="group"/> on and the others of <paramref name="groups"/>
    /// off.
    /// </summary>
    private static (string Name, object Value)[] OnlyOn(string group, IEnumerable<string> groups) =>
        [.. groups.Distinct().Select(name => (name, name == group))];
}