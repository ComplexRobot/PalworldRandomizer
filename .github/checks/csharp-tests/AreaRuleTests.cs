using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests that the rules of the areas hold whichever areas and characters are chosen, and that an area in which nothing
/// may spawn is empty.
/// </summary>
public sealed class AreaRuleTests : ChoiceTests {
    /// <summary>The key of the first cage.</summary>
    private const string _firstCage = $"Cage:{Cage}";

    /// <summary>
    /// A cage holds no human and no Pal that is too rare for it, although the first cage is not chosen.
    /// </summary>
    [Test]
    public void LaterCagesFollowTheRulesOfCages() {
        AreaData cage = Named(GenerateWith(new() { [SettingNames.RandomizeCages] = [_firstCage] }),
            "MadeUpLaterField");
        Assert.That(cage.Modified);
        Assert.That(Characters(cage), Has.Member(Pal).And.No.Member(RarePal));
        Assert.That(Characters(cage).Where(name => !Game.PalData[name].IsPal), Is.Empty);
    }

    /// <summary>
    /// An egg holds no human, although neither the first egg nor a cage is chosen.
    /// </summary>
    [Test]
    public void LaterEggsFollowTheRulesOfEggs() {
        AreaData egg = Named(GenerateWith(new() { [SettingNames.RandomizeEggs] = [Egg] },
            (SettingNames.RandomizeCages, false)), "bp_palmapobjectspawner_palegg_second.uasset");
        Assert.That(egg.Modified);
        Assert.That(Characters(egg), Has.Member(Pal));
        Assert.That(Characters(egg).Where(name => !Game.PalData[name].IsPal), Is.Empty);
    }

    /// <summary>
    /// With one group for each overworld boss, the companions of the bosses start anew at the first chosen boss area:
    /// three areas share three Pals without a repetition, although the first boss area of the game is not chosen.
    /// </summary>
    [Test]
    public void LaterBossAreasShareTheCompanions([Range(1, 10)] int seed) {
        string[] sizes = [SettingNames.GroupMin, SettingNames.GroupMax, SettingNames.GroupMinBoss,
            SettingNames.GroupMaxBoss];
        List<AreaData> areas = GenerateOnly([BossPal, Pal, PlainPal, IceWitch], [IceBossArea],
            [(SettingNames.FieldBossExtended, false), (SettingNames.RandomSeed, seed),
                .. sizes.Select(name => (name, 2))]);
        string[] bossAreas = [NamedBossArea, PartnerBossArea, BossArea];
        Assert.That(bossAreas.SelectMany(name => Characters(Named(areas, name))).Where(name => name != BossPal),
            Is.EquivalentTo([Pal, PlainPal, IceWitch]));
    }

    /// <summary>
    /// A generation without an area changes nothing.
    /// </summary>
    [Test]
    public void AGenerationNeedsNoArea() {
        IEnumerable<string> groups = Game.AreaData.Values.Select(MemberGroups.GroupOf).Distinct();
        Assert.That(Generate([.. groups.Select(group => (group, false))]).Select(area => area.Modified),
            Is.Not.Empty.And.All.False);
    }

    /// <summary>
    /// A generation without a character empties every area, and the generated files hold no character either.
    /// </summary>
    [Test]
    public void AGenerationNeedsNoCharacter(
        [Values(SettingNames.MethodFull, SettingNames.MethodCustomSize, LocalSwap,
            SettingNames.MethodGlobalSwap)] string method, [Values] bool areGroupsOriginal) {
        List<AreaData> areas = GenerateOnly([], [],
            [(SettingNames.StartSheepBall, false), .. Method(method), .. Groups(areGroupsOriginal)]);
        Assert.That(areas.Select(area => (area.Modified, area.SpawnEntries.Count)), Is.All.EqualTo((true, 0)));
        string[] lines = FileModify.GenerateCsv(Game, areas).TrimEnd().Split(Environment.NewLine);
        Assert.That(FileModify.ConvertCsv(Game, lines).Select(area => area.SpawnEntries.Count), Is.All.Zero);
        Assert.That(FileModify.GeneratePalSchema(Game, areas, Settings()).Select(file => file.JsonData),
            Is.Not.Empty.And.None.Contains(Pal));
    }

    /// <summary>
    /// No Randomization empties an area whose characters are not chosen.
    /// </summary>
    [Test]
    public void NoRandomizationEmptiesAnArea() {
        AreaData area = Named(GenerateOnly([PlainPal], [], Method(SettingNames.MethodNone)), FieldArea);
        Assert.That((area.Modified, area.SpawnEntries.Count), Is.EqualTo((true, 0)));
    }

    /// <summary>
    /// With only a human chosen, the cages and eggs are empty and the overworld is not.
    /// </summary>
    [Test]
    public void HumansLeaveCagesAndEggsEmpty(
        [Values(SettingNames.MethodFull, SettingNames.MethodCustomSize, LocalSwap,
            SettingNames.MethodGlobalSwap)] string method) {
        List<AreaData> areas = GenerateOnly([LeadingHuman], [], Method(method));
        string[] names = [Cage, Egg, FieldArea];
        Assert.That(names.Select(name => SpawnedCharacters([Named(areas, name)])),
            Is.EqualTo((string[][])[[], [], [LeadingHuman]]));
    }

    /// <summary>
    /// With Vanilla Restrict on, an area whose original characters are not chosen is empty.
    /// </summary>
    [Test]
    public void VanillaRestrictLeavesAreasEmpty() {
        List<AreaData> areas = GenerateOnly([PlainPal], [], (SettingNames.VanillaRestrict, true));
        string[] names = [Cage, Egg, FieldArea, PlainArea];
        Assert.That(names.Select(name => SpawnedCharacters([Named(areas, name)])),
            Is.EqualTo((string[][])[[], [], [], [PlainPal]]));
    }

    /// <summary>
    /// A rare Pal that only boss areas may hold stays out of the overworld, although nothing else can spawn there but
    /// the added bosses.
    /// </summary>
    [Test]
    public void ARarePalStaysOutOfTheOverworld() {
        (string, object) filter = (SettingNames.Rarity9UpBossOnly, true);
        Assert.That(Named(GenerateOnly([RarePal], [], filter), FieldArea).SpawnEntries, Is.Empty);
        Assert.That(SpawnedCharacters([Named(GenerateOnly([RarePal, BossPal], [], filter), FieldArea)]),
            Is.EqualTo([BossPal]));
    }

    /// <summary>
    /// A Pal whose rarity has the weight 0 spawns nowhere, although it is the only chosen one.
    /// </summary>
    [Test]
    public void ARarityWithoutWeightStaysAway() {
        int[] weights = [.. new SettingsMetadata().Defaults().IntList(SettingNames.WeightCustom)];
        weights[Game.PalData[PlainPal].Rarity] = 0;
        Assert.That(SpawnedCharacters(GenerateOnly([PlainPal], [], (SettingNames.WeightCustom, weights))), Is.Empty);
    }

    /// <summary>
    /// A group stays smaller than its size when the filters of rare Pals and of warlike humans leave nothing for it.
    /// </summary>
    [Test]
    public void AGroupEndsWhenNothingFitsIt() {
        AreaData area = Named(GenerateOnly([RarePal, WarlikeHuman], [], (SettingNames.GroupMin, 3),
            (SettingNames.GroupMax, 3), (SettingNames.Rarity8UpSolo, false), (SettingNames.Rarity8UpSanity, true)),
            FieldArea);
        Assert.That(area.SpawnEntries.Select(entry => entry.SpawnList.Count), Is.Not.Empty.And.All.EqualTo(2));
    }
}