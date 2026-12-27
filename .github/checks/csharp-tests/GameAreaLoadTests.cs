using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace CSharpTests;

/// <summary>
/// Tests of the areas and lists that a loading takes from the game files, which are those of version 2.16.6.
/// </summary>
public sealed class GameAreaLoadTests : GameAreaTests {
    /// <summary>
    /// The spawners of human bosses are no areas.
    /// </summary>
    [Test]
    public void HumanBossSpawnersAreNoAreas() =>
        Assert.That(Game.AreaData.Keys, Has.None.Contains("NPCSpawnerBossBase"));

    /// <summary>
    /// The humans that only accompany a human boss are in no group that the randomizer learns from.
    /// </summary>
    [Test]
    public void HelpersOfHumanBossesAreNoSoloGroups() => Assert.That(Game.SoloEntries.Keys, Has.No.Member(Human));

    /// <summary>
    /// The first boss area is a pal spawner.
    /// </summary>
    [Test]
    public void TheFirstBossIsAPalSpawner() => Assert.That(Game.FirstBoss, Is.EqualTo(NamedBossArea));

    /// <summary>
    /// The pal spawners have the order of their paths, then come the cages and the eggs.
    /// </summary>
    [Test]
    public void AreasHaveTheOrderOfTheirPaths() => Assert.That(Game.AreaData.Values.Select(area => area.Filename),
        Is.EqualTo([BossArea, DungeonArea, FieldArea, NamedBossArea, PlainArea, Cage, Egg]));

    /// <summary>
    /// A spawner whose name starts with small letters is no area.
    /// </summary>
    [Test]
    public void ASpawnerInSmallLettersIsNoArea() =>
        Assert.That(Game.AreaData.Keys, Has.None.StartsWith("bp_palspawner"));

    /// <summary>
    /// A spawner whose name holds the word boss is a boss area, although its characters are no bosses.
    /// </summary>
    [Test]
    public void TheWordBossMakesABossArea() {
        AreaData area = Game.AreaData[NamedBossArea];
        Assert.That((area.IsBoss, area.IsFieldBoss, area.IsField), Is.EqualTo((true, true, false)));
    }

    /// <summary>
    /// The pal KingWhale has a boss form, and is no raid boss itself.
    /// </summary>
    [Test]
    public void KingWhaleHasABossForm() {
        Assert.That(Game.BossName, Does.ContainKey("KingWhale").WithValue("BOSS_KingWhale"));
        Assert.That(Game.RaidBossNames, Is.Empty);
    }
}