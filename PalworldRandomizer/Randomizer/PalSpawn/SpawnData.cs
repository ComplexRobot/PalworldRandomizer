using System.ComponentModel;
using System.Text.RegularExpressions;

namespace PalworldRandomizer.Randomizer.PalSpawn;

/// <summary>One character in a spawn group: its internal name and its level and count ranges.</summary>
public partial class SpawnData : INotifyPropertyChanged {
    /// <summary>The internal character name, a key of <see cref="Data.PalData"/>.</summary>
    public string Name { get; set; } = string.Empty;
    /// <summary>The lowest level the character spawns at.</summary>
    public int MinLevel { get; set; } = 1;
    /// <summary>The highest level the character spawns at.</summary>
    public int MaxLevel { get; set; } = 1;
    /// <summary>The smallest number of this character spawned with the group.</summary>
    public int MinCount { get; set; } = 1;
    /// <summary>The largest number of this character spawned with the group.</summary>
    public int MaxCount { get; set; } = 1;
    /// <inheritdoc/>
    public event PropertyChangedEventHandler? PropertyChanged;
    /// <summary>Raises <see cref="PropertyChanged"/> for the property named <paramref name="name"/>.</summary>
    public void NotifyPropertyChanged(string name) => PropertyChanged?.Invoke(this, new(name));
    /// <summary>Creates a spawn with an empty name and a level and count of 1.</summary>
    public SpawnData() { }
    /// <summary>Returns a copy with the same name, level range and count range.</summary>
    public SpawnData Clone() => new() {
        Name = Name,
        MinLevel = MinLevel,
        MaxLevel = MaxLevel,
        MinCount = MinCount,
        MaxCount = MaxCount
    };
    /// <summary>
    /// Creates a spawn of <paramref name="characterName"/> with a count range from <paramref name="minSize"/> to
    /// <paramref name="maxSize"/> and a level range from 1 to 4.
    /// </summary>
    public SpawnData(string characterName, int minSize, int maxSize) {
        Name = characterName;
        MinCount = minSize;
        MaxCount = maxSize;
        MaxLevel = 4;
    }

    /// <summary>
    /// Creates a spawn of one <paramref name="characterName"/> with a level range from 1 to 4.
    /// </summary>
    public SpawnData(string characterName) {
        Name = characterName;
        MaxLevel = 4;
    }

    /// <summary>
    /// Matches a character name. Group 3 holds the name without a <c>BOSS_</c>, <c>GYM_</c>, <c>RAID_</c>,
    /// <c>PREDATOR_</c> or <c>SUMMON_</c> prefix and without a numeric, <c>_MAX</c> or <c>_Oilrig</c> suffix.
    /// </summary>
    [GeneratedRegex("^((BOSS|GYM|RAID|PREDATOR|SUMMON)_)?(.+?)(_([0-9]+(_.+)?|MAX|Oilrig))?$", RegexOptions.IgnoreCase)]
    private static partial Regex baseNameRegex();

    /// <summary>
    /// <see cref="Name"/> without a <c>BOSS_</c>, <c>GYM_</c>, <c>RAID_</c>, <c>PREDATOR_</c> or <c>SUMMON_</c> prefix
    /// and without a numeric, <c>_MAX</c> or <c>_Oilrig</c> suffix. A name ending in <c>_Otomo</c> is returned whole.
    /// </summary>
    public string BaseName => Name.EndsWith("_Otomo", StringComparison.OrdinalIgnoreCase)
        ? Name
        : baseNameRegex().Match(Name).Groups[3].Value;
}