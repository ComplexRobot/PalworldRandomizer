using System.Text;

namespace PalworldRandomizer.Randomizer.PalSpawn;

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
    /// <summary>
    /// Appends the weight line (<see cref="PrintInfo"/>) and one line per spawn (<see cref="PrintEntries"/>) to
    /// <paramref name="stringBuilder"/>.
    /// </summary>
    public void Print(StringBuilder stringBuilder) {
        PrintInfo(stringBuilder);
        PrintEntries(stringBuilder);
    }
    /// <summary>
    /// Appends a line with the weight, followed by <c>(Night)</c> for a night-only group, to
    /// <paramref name="stringBuilder"/>.
    /// </summary>
    public void PrintInfo(StringBuilder stringBuilder) {
        stringBuilder.AppendJoin(null, ["Weight: ", Weight, (NightOnly ? " (Night)" : "")]);
        stringBuilder.AppendLine();
    }
    /// <summary>
    /// Appends one line per spawn in <see cref="SpawnList"/> to <paramref name="stringBuilder"/>.
    /// </summary>
    public void PrintEntries(StringBuilder stringBuilder)
        => SpawnList.ForEach(spawnData => spawnData.Print(stringBuilder));

    /// <inheritdoc/>
    public override string? ToString() => string.Join(",", SpawnList);
}