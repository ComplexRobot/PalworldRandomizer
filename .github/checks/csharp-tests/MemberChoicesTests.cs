using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace CSharpTests;

/// <summary>
/// Tests that a generation changes only the chosen areas and spawns only the chosen characters in them.
/// </summary>
public sealed class MemberChoicesTests : ChoiceTests {
    /// <summary>The quest form of <see cref="MadeUpGameFileTests.Pal"/>.</summary>
    private const string _questPal = $"Quest_{Pal}";

    /// <summary>The invader form of <see cref="ChoiceTests.LeadingHuman"/>.</summary>
    private const string _invader = $"{LeadingHuman}_Invader";

    /// <summary>The boss of <c>BlackCentaur</c>.</summary>
    private const string _centaurBoss = $"BOSS_{CharacterNames.BlackCentaur}";

    /// <summary>
    /// A changed area has the opposite state of the switch of its group, and the others of the group follow the switch.
    /// </summary>
    [Test]
    public void AnAreaFollowsItsOwnChoice([Values] bool isGroupOn) {
        List<AreaData> areas = GenerateWith(new() { [SettingNames.RandomizeField] = [FieldArea] },
            (SettingNames.RandomizeField, isGroupOn));
        IEnumerable<string> group = Game.AreaData.Where(area =>
            MemberGroups.GroupOf(area.Value) == SettingNames.RandomizeField).Select(area => area.Key);
        Assert.That(group.Where(key => Named(areas, key).Modified),
            Is.EquivalentTo(group.Where(key => (key == FieldArea) != isGroupOn)).And.Not.Empty);
    }

    /// <summary>
    /// Lamball At Start keeps the area of the start as it is, although it is chosen.
    /// </summary>
    [Test]
    public void LamballAtStartKeepsItsArea([Values] bool isOn) {
        AreaData area = Game.AreaData[AssetPaths.SheepBallSpawner];
        string group = MemberGroups.GroupOf(area);
        List<AreaData> areas = GenerateWith(new() { [group] = [area.Key] }, (group, false),
            (SettingNames.StartSheepBall, isOn));
        Assert.That(Named(areas, area.Filename).Modified, Is.EqualTo(!isOn));
    }

    /// <summary>
    /// A changed character has the opposite state of the switch of its group.
    /// </summary>
    [Test]
    public void ACharacterFollowsItsOwnChoice([Values] bool isGroupOn) {
        IEnumerable<string> characters = SpawnedCharacters(GenerateWith(
            new() { [SettingNames.SpawnPals] = [Pal] }, (SettingNames.SpawnPals, isGroupOn)));
        Assert.That((characters.Contains(Pal), characters.Contains(PlainPal)), Is.EqualTo((!isGroupOn, isGroupOn)));
    }

    /// <summary>
    /// A changed member counts only in the group that holds it, and a name that the game lacks does nothing.
    /// </summary>
    [TestCase(SettingNames.SpawnHumans, Pal)]
    [TestCase(SettingNames.SpawnPals, "MadeUpMissingPal")]
    public void AnUnknownMemberDoesNothing(string group, string name) =>
        Assert.That(SpawnedCharacters(GenerateWith(new() { [group] = [name] })),
            Is.EquivalentTo(SpawnedCharacters(Generate())).And.Member(Pal));

    /// <summary>
    /// A character that is the only chosen one spawns without any other. The original groups give a companion to each
    /// but <c>WorldTreeDragon</c>, or hold it as one.
    /// </summary>
    [Test]
    public void AChosenCharacterSpawnsAlone(
        [Values(LeadingHuman, WarlikeHuman, CharacterNames.WhiteDeer, PartnerBoss, _centaurBoss,
            $"BOSS_{CharacterNames.WhiteDeer}", $"{BossPal}_Dark", CharacterNames.WorldTreeDragon, IceWitch,
            $"BOSS_{IceWitch}")] string character, [Values] bool areGroupsOriginal) =>
        Assert.That(SpawnedCharacters(GenerateOnly([character], [], Groups(areGroupsOriginal))),
            Is.EqualTo([character]).IgnoreCase);

    /// <summary>
    /// The boss of <c>BlackCentaur</c> has no original group of its own while the group of another boss holds it.
    /// </summary>
    [Test]
    public void ABossStaysInTheGroupOfItsPartner() {
        AreaData area = Named(GenerateOnly([PartnerBoss, _centaurBoss], [], Groups(true)), PartnerBossArea);
        Assert.That(area.SpawnEntries.Select(entry => string.Join(',', entry.SpawnList.Select(spawn => spawn.Name))),
            Is.Not.Empty.And.All.EqualTo($"{PartnerBoss},{_centaurBoss}"));
    }

    /// <summary>
    /// A raid boss that the game data calls no boss stays in the boss areas when only bosses may be that rare.
    /// </summary>
    [Test]
    public void ARaidBossPassesTheFilterOfBosses() => Assert.That(SpawnedCharacters(GenerateOnly(
        [CharacterNames.WorldTreeDragon], [], (SettingNames.Rarity9UpBossOnly, true))),
        Is.EqualTo([CharacterNames.WorldTreeDragon]));

    /// <summary>
    /// The forms for quests and invaders stay in their area when they are chosen, and not when only the Pal and the
    /// human without the addition are.
    /// </summary>
    [Test]
    public void FormsFollowTheirOwnChoice([Values] bool areFormsChosen) {
        string[] forms = [_questPal, _invader];
        List<AreaData> areas = GenerateOnly(areFormsChosen ? forms : [Pal, LeadingHuman], [],
            Method(SettingNames.MethodNone));
        Assert.That(Characters(Named(areas, "BP_PalSpawner_Sheets_forms.uasset")),
            Is.EqualTo(areFormsChosen ? forms : []));
    }

    /// <summary>
    /// A chosen character stays in an original group that writes its name in another case.
    /// </summary>
    [Test]
    public void TheCaseOfANameDoesNotMatter() =>
        Assert.That(Characters(Named(Generate(Method(SettingNames.MethodNone)), IceBossArea)),
            Is.EqualTo([$"BOSS_{IceWitch}", IceWitch]).IgnoreCase);

    /// <summary>
    /// Add To Vanilla and Merge Vanilla keep a character that is not chosen while their filter is off.
    /// </summary>
    [TestCase(SettingNames.VanillaPlus, SettingNames.VanillaPlusFilter)]
    [TestCase(SettingNames.VanillaMerge, SettingNames.VanillaMergeFilter)]
    public void WithoutTheFilterTheOriginalCharactersStay(string setting, string filter) =>
        Assert.That(Characters(Named(Generate((setting, true), (filter, false)), FieldArea)), Has.Member(Human));

    /// <summary>
    /// With every group on, Additional Symbols included, each character of the game spawns.
    /// </summary>
    [Test]
    public void EveryCharacterSpawns([Values] bool areGroupsOriginal) => Assert.That(
        SpawnedCharacters(Generate([(SettingNames.SpawnAdditionalSymbols, true), .. Groups(areGroupsOriginal)]))
            .Distinct(StringComparer.OrdinalIgnoreCase),
        Is.EquivalentTo(new MemberGroups(Game).CharacterGroups.Keys).IgnoreCase);
}