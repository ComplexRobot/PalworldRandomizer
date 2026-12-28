using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of generations, whose areas follow the rules of version 2.16.6. Every group has one character, and the only
/// humans of the generations are the tower human and the human boss, because the made-up game files lack the others.
/// </summary>
public sealed class RandomizeTests : GameAreaTests {
    /// <summary>
    /// The rarity that only the pal of <see cref="GameAreaTests.PlainArea"/> has, as areas_archive of
    /// made_up_game_files.py sets it.
    /// </summary>
    private const int _plainPalRarity = 2;

    /// <summary>
    /// The bosses that Bosses Everywhere adds to an overworld area follow the night setting of overworld pals: the
    /// nocturnal ones spawn only at night.
    /// </summary>
    [Test]
    public void AddedBossesFollowTheNightSettingOfPals() {
        AreaData area = Named(Generate(), FieldArea);
        Assert.That(NightFlags(area, BossNightPal), Is.Not.Empty.And.All.True);
        Assert.That(NightFlags(area, BossPal), Is.Not.Empty.And.All.False);
    }

    /// <summary>
    /// With Multiple Overworld Boss Spawns off, Bosses Everywhere still adds every boss to an overworld area.
    /// </summary>
    [Test]
    public void AddedBossesAreNotLimitedToOneGroup() {
        List<AreaData> areas = Generate((SettingNames.FieldBossExtended, false));
        Assert.That(Characters(Named(areas, FieldArea)), Is.SupersetOf(Game.BossName.Values));
    }

    /// <summary>
    /// Boss eggs get their chance of 5 percent, because no egg goes to a list of the night.
    /// </summary>
    [Test]
    public void BossEggsHaveTheirChance() {
        AreaData area = Named(Generate(), Egg);
        double bosses = area.SpawnEntries.Where(entry => Game.IsBoss(entry.SpawnList[0])).Sum(entry => entry.Weight);
        Assert.That(bosses / area.SpawnEntries.Sum(entry => (double)entry.Weight), Is.EqualTo(0.05).Within(0.005));
    }

    /// <summary>
    /// No pal of a cage or an egg is limited to the night.
    /// </summary>
    [TestCase(Cage)]
    [TestCase(Egg)]
    public void CagesAndEggsHaveNoNight(string filename) =>
        Assert.That(Named(Generate(), filename).SpawnEntries.Select(entry => entry.NightOnly),
            Is.Not.Empty.And.All.False);

    /// <summary>
    /// With Overworld Pals off, the cages and eggs are still randomized, and the overworld is not.
    /// </summary>
    [Test]
    public void CagesAndEggsDoNotFollowOverworldPals() {
        List<AreaData> areas = Generate((SettingNames.RandomizeField, false));
        string[] filenames = [Cage, Egg, FieldArea];
        Assert.That(filenames.Select(filename => Named(areas, filename).Modified), Is.EqualTo([true, true, false]));
    }

    /// <summary>
    /// Global Species Swap leaves an area without added bosses when none of its characters has a boss form.
    /// </summary>
    [Test]
    public void GlobalSwapWorksWithoutABossForm() {
        List<AreaData> areas = Generate((SettingNames.MethodFull, false), (SettingNames.MethodGlobalSwap, true),
            (SettingNames.FieldBossExtended, false));
        Assert.That(Named(areas, PlainArea).SpawnEntries, Has.Count.EqualTo(2));
    }

    /// <summary>
    /// A generation works with every group of humans off.
    /// </summary>
    [Test]
    public void AGenerationNeedsNoHumans() =>
        Assert.That(() => Generate((SettingNames.SpawnTowerHumans, false)), Throws.Nothing);

    /// <summary>
    /// Filter Vanilla removes a character that no setting allows from the groups that Add To Vanilla or Merge Vanilla
    /// keeps.
    /// </summary>
    [TestCase(SettingNames.VanillaPlus)]
    [TestCase(SettingNames.VanillaMerge)]
    public void FilterVanillaRemovesCharacters(string setting) =>
        Assert.That(Characters(Named(Generate((setting, true)), FieldArea)), Is.Not.Empty.And.No.Member(Human));

    /// <summary>
    /// A generation leaves a rarity weight of 0 in the settings that it receives, so a second one with the same
    /// settings gives the same areas.
    /// </summary>
    [Test]
    public void AGenerationLeavesItsSettingsUnchanged() {
        int[] weights = [.. new SettingsMetadata().Defaults().IntList(SettingNames.WeightCustom)];
        weights[_plainPalRarity] = 0;
        SettingValues settings = Settings((SettingNames.RandomSeed, 1), (SettingNames.WeightCustom, weights));
        string first = GeneratedCsv(settings);
        string second = GeneratedCsv(settings);

        using (Assert.EnterMultipleScope()) {
            Assert.That(second, Is.EqualTo(first));
            Assert.That(settings.IntList(SettingNames.WeightCustom)[_plainPalRarity], Is.Zero);
        }
    }

    /// <summary>
    /// Generates the areas with <see cref="Settings"/> and <paramref name="changes"/>.
    /// </summary>
    private List<AreaData> Generate(params (string Name, object Value)[] changes) =>
        Randomize.GeneratePalSpawns(Game, Settings(changes), false);

    /// <summary>
    /// The text of a CSV file for a generation with <paramref name="settings"/>.
    /// </summary>
    private string GeneratedCsv(SettingValues settings) =>
        FileModify.GenerateCsv(Game, Randomize.GeneratePalSpawns(Game, settings, false));

    /// <summary>
    /// The default settings with groups of one character and <paramref name="changes"/>.
    /// </summary>
    private static SettingValues Settings(params (string Name, object Value)[] changes) {
        SettingValues settings = new SettingsMetadata().Defaults();
        string[] missingHumans = [SettingNames.SpawnHumans, SettingNames.SpawnPolice, SettingNames.SpawnGuards,
            SettingNames.SpawnTraders, SettingNames.SpawnPalTraders, SettingNames.SpawnSpecial,
            SettingNames.SpawnUselessHumans, SettingNames.SpawnVillagers];
        string[] groupSizes = [SettingNames.GroupMax, SettingNames.GroupMinBoss, SettingNames.GroupMaxBoss];

        foreach (string name in missingHumans) {
            settings.Set(name, false);
        }

        foreach (string name in groupSizes) {
            settings.Set(name, 1);
        }

        foreach ((string name, object value) in changes) {
            settings.Set(name, value);
        }

        return settings;
    }

    /// <summary>
    /// Whether each group of <paramref name="area"/> that starts with <paramref name="character"/> is limited to the
    /// night.
    /// </summary>
    private static IEnumerable<bool> NightFlags(AreaData area, string character) =>
        area.SpawnEntries.Where(entry => entry.SpawnList[0].Name == character).Select(entry => entry.NightOnly);
}