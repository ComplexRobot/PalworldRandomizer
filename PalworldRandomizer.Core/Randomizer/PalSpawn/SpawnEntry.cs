namespace PalworldRandomizer.Core.Randomizer.PalSpawn;

/// <summary>
/// A spawn group containing meta data and a list of character spawn data
/// </summary>
public class SpawnEntry {
    /// <summary>The weight of this group relative to the other entries of its area.</summary>
    public int Weight { get; set; } = 10;
    /// <summary>Whether the group spawns only at night.</summary>
    public bool NightOnly { get; set; } = false;
    /// <summary>The characters spawned together in this group.</summary>
    public List<SpawnData> SpawnList { get; set; } = [];
    /// <summary>Returns a deep copy of the entry.</summary>
    public SpawnEntry Clone() => new() {
        Weight = Weight,
        NightOnly = NightOnly,
        SpawnList = SpawnList.ConvertAll(spawnData => spawnData.Clone())
    };
}