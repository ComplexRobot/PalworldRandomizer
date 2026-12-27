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
}