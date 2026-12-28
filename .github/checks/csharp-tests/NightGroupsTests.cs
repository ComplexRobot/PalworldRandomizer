using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace CSharpTests;

/// <summary>
/// Tests of generations that equalize the rarity of areas and have more night groups than others.
/// </summary>
public sealed class NightGroupsTests : ChoiceTests {
    /// <summary>The number of groups of all overworld areas together.</summary>
    private const int _groupCount = 31;

    /// <inheritdoc/>
    protected override string Archive => MadeUpGameFiles.NightArchive;

    /// <summary>
    /// Each overworld area keeps its number of groups, and no group is lost or doubled, although two areas have far
    /// more groups than the others. The characters are drawn in turn, so each of the 31 Pals has one group, and the
    /// only nocturnal Pal has all of them. The Pals have different rarities, so some areas get their last groups by the
    /// average rarity.
    /// </summary>
    [Test]
    public void EachAreaKeepsItsNumberOfGroups([Range(1, 10)] int seed, [Values] bool isOnlyNocturnal) {
        string[] characters = isOnlyNocturnal ? ["MadeUpNightPal"]
            : [.. new MemberGroups(Game).CharactersOf(SettingNames.SpawnPals)];
        List<AreaData> areas = GenerateOnly(characters, [], [.. Method(LocalSwap), (SettingNames.RandomSeed, seed)]);
        string[] keys = [.. Game.AreaData.Where(area =>
            MemberGroups.GroupOf(area.Value) == SettingNames.RandomizeField).Select(area => area.Key)];
        Assert.That(keys.Select(key => Named(areas, key).SpawnEntries.Count),
            Is.EqualTo(keys.Select(key => Game.AreaData[key].SpawnEntries.Count)));
        Assert.That(keys.SelectMany(key => Characters(Named(areas, key))),
            Is.EquivalentTo(Enumerable.Range(0, _groupCount).Select(index => characters[index % characters.Length])));
    }
}