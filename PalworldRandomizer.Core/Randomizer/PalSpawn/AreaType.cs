namespace PalworldRandomizer.Core.Randomizer.PalSpawn;

/// <summary>
/// The spawn type of the area.
/// </summary>
public enum AreaType {
    /// <summary>Unknown type.</summary>
    Undefined,
    /// <summary>Pal spawner.</summary>
    Pal,
    /// <summary>Cage in an enemy camp.</summary>
    Cage,
    /// <summary>Overworld egg spawner.</summary>
    Egg,
    /// <summary>Overworld human boss spawn with solo human and optionally a pal.</summary>
    HumanBossMono,
    /// <summary>Overworld human boss spawn with 3 humans (boss + 2 adds).</summary>
    HumanBossSquad,
}