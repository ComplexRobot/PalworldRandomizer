using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace CSharpTests;

/// <summary>
/// Tests of generations with choices of single areas and characters.
/// </summary>
public abstract class ChoiceTests : GameAreaTests {
    /// <summary>The setting of the method Match Vanilla Groups Count, which the randomizer does not name.</summary>
    protected const string LocalSwap = "MethodLocalSwap";

    /// <summary>The Pal of <see cref="GameAreaTests.PlainArea"/>, the only one of its rarity.</summary>
    protected const string PlainPal = "MadeUpPlainPal";

    /// <summary>The Pal that is too rare for a cage.</summary>
    protected const string RarePal = "MadeUpRarePal";

    /// <summary>The Pal whose name the original groups write in another case.</summary>
    protected const string IceWitch = "IceWitch";

    /// <summary>The human that leads an original group with <see cref="WarlikeHuman"/>.</summary>
    protected const string LeadingHuman = "Hunter_Bat";

    /// <summary>The human that attacks on sight.</summary>
    protected const string WarlikeHuman = "Hunter_Rifle";

    /// <summary>The boss that leads an original group with the boss of <c>BlackCentaur</c>.</summary>
    protected const string PartnerBoss = "BOSS_MadeUpPartner";

    /// <summary>
    /// The boss area with the boss and the Pal <see cref="IceWitch"/>, the first boss area by its name.
    /// </summary>
    protected const string IceBossArea = "BP_PalSpawner_Sheets_ice_boss.uasset";

    /// <summary>The boss area of <see cref="PartnerBoss"/>.</summary>
    protected const string PartnerBossArea = "BP_PalSpawner_Sheets_partner_boss.uasset";

    /// <inheritdoc/>
    protected override string Archive => MadeUpGameFiles.ChoicesArchive;

    /// <summary>
    /// Generates the areas with <paramref name="characters"/> as the only chosen characters, with the state of the
    /// areas whose keys are <paramref name="changedAreas"/> opposite to their groups, and with
    /// <paramref name="changes"/>.
    /// </summary>
    protected List<AreaData> GenerateOnly(string[] characters, string[] changedAreas,
        params (string Name, object Value)[] changes) {
        IReadOnlyDictionary<string, string> groups = new MemberGroups(Game).CharacterGroups;
        var changedMembers = characters
            .Select(name => (Name: name, Group: groups[name]))
            .Concat(changedAreas.Select(key => (Name: key, Group: MemberGroups.GroupOf(Game.AreaData[key]))))
            .GroupBy(member => member.Group, member => member.Name)
            .ToDictionary(group => group.Key, group => group.ToArray());
        return GenerateWith(changedMembers, [.. groups.Values.Distinct().Select(group => (group, false)), .. changes]);
    }

    /// <summary>
    /// The changes of the settings that select <paramref name="method"/> as the method.
    /// </summary>
    protected static (string Name, object Value)[] Method(string method) =>
        [(SettingNames.MethodFull, false), (method, true)];

    /// <summary>
    /// The changes of the settings that select the original groups when <paramref name="areOriginal"/> is set, and
    /// random ones otherwise.
    /// </summary>
    protected static (string Name, object Value)[] Groups(bool areOriginal) =>
        [(SettingNames.GroupVanilla, areOriginal), (SettingNames.GroupRandom, !areOriginal)];
}