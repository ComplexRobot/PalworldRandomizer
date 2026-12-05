using System.ComponentModel;
using System.Globalization;
using System.Text;
using System.Text.RegularExpressions;

namespace PalworldRandomizer.Randomizer.PalSpawn;

/// <summary>One character in a spawn group: its internal name and its level and count ranges.</summary>
public partial class SpawnData : INotifyPropertyChanged {
    /// <summary>
    /// <see langword="true"/> if the character is a pal, <see langword="false"/> if it is a human, as recorded in
    /// <see cref="Data.PalData"/>.
    /// </summary>
    public bool IsPal => Data.PalData[Name].IsPal;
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
    /// <summary>
    /// Appends one line describing the spawn to <paramref name="stringBuilder"/>: <see cref="ResolvedName"/>, a boss
    /// tag for a pal boss or the internal name for a human, the level range and the count range.
    /// </summary>
    public void Print(StringBuilder stringBuilder) {
        object[] nameAppend = IsPal ? [(IsBoss ? " {BOSS}" : "")] : [" (", Name, ")"];
        object[] levelStrings = MinLevel == MaxLevel ? [MinLevel] : [MinLevel, "-", MaxLevel];
        object[] countStrings = MinCount == MaxCount ? [MinCount] : [MinCount, "-", MaxCount];
        stringBuilder.AppendJoin(null,
            ["  ", ResolvedName, .. nameAppend, " <> Lv. ", .. levelStrings, ", Count: ", .. countStrings]);
        stringBuilder.AppendLine();
    }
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
    /// Matches a character name. The <c>prefix</c> group holds a <c>RAID_</c>, <c>PREDATOR_</c>, <c>SUMMON_</c> or
    /// <c>Quest_</c> prefix and the <c>suffix</c> group a variant suffix such as a number, <c>MAX</c>,
    /// <c>Oilrig</c>, <c>Otomo</c> or <c>Tower</c>; <see cref="ResolvedName"/> shows both.
    /// </summary>
    [GeneratedRegex(
        "^(?<prefix>(RAID|PREDATOR|SUMMON|Quest(_[^_]+)?)_)?"
            + ".+?"
            + "(_(?<suffix>([0-9]+(_.+)?|MAX|Oilrig|Otomo|Hand_(Left|Right)"
            + "|Head|Tower|Quest(_(Friend|Enemy))?|BossRush)(_[0-9]+)?))?$",
        RegexOptions.IgnoreCase | RegexOptions.ExplicitCapture)]
    private static partial Regex nameSuffixRegex();

    /// <summary>
    /// The English display name from <see cref="Data.PalName"/>. For a pal it adds a flower to a <c>_Flower</c>
    /// variant, the base pal's name to a <c>POLICE_</c> variant, or else the name's prefix and suffix in parentheses,
    /// in title case with hyphens between the words.
    /// </summary>
    public string ResolvedName {
        get {
            if (Data.PalData[Name].IsPal) {
                if (Name.EndsWith("_Flower")) {
                    return $"{Data.PalName[Name]}🌺";
                }

                if (Name.StartsWith("POLICE_", StringComparison.OrdinalIgnoreCase)) {
                    return $"{Data.PalName[Name]} ({Data.PalName[Name["POLICE_".Length..]]})";
                }

                Match match = nameSuffixRegex().Match(Name);

                if (match.Groups["prefix"].Value.Length != 0 || match.Groups["suffix"].Value.Length != 0) {
                    return $"{Data.PalName[Name]} ({CultureInfo.InvariantCulture.TextInfo.ToTitleCase(
                    (
                        match.Groups["prefix"].Value + match.Groups["suffix"].Value
                    ).Trim('_').Replace('_', ' ').ToLower()).Replace(' ', '-')})";
                }
            }

            return Data.PalName[Name];
        }
    }
    /// <summary>
    /// The name shown in the spawn editor: <see cref="ResolvedName"/> for a pal, <see cref="Name"/> for a human.
    /// Setting it looks up the internal name in <see cref="Data.SimpleName"/>, keeps a pal a boss if the previous
    /// character was one, and raises <see cref="PropertyChanged"/> for <see cref="IsBoss"/> when that changed and
    /// for <see cref="BossChangeable"/>. Setting <see langword="null"/> does nothing.
    /// </summary>
    public string SimpleName {
        get => IsPal ? ResolvedName : Name;
        set {
            if (value == null) {
                return;
            }

            bool wasBoss = IsBoss;
            Name = Data.SimpleName[value];
            IsBoss = (IsBoss || wasBoss) && IsPal;

            if (IsBoss != wasBoss) {
                NotifyPropertyChanged(nameof(IsBoss));
            }

            NotifyPropertyChanged(nameof(BossChangeable));
        }
    }
    /// <summary>
    /// Whether the character is a boss variant. Setting it on a pal switches <see cref="Name"/> to the boss name from
    /// <see cref="Data.BossName"/>, or back to the name after the first <c>_</c> if that character exists. Nothing
    /// changes for a human or when no such name exists.
    /// </summary>
    public bool IsBoss {
        get => Data.PalData[Name].IsBoss;
        set {
            if (!Data.PalData[Name].IsPal) {
                return;
            }

            if (value != IsBoss) {
                if (value) {
                    if (Data.BossName.TryGetValue(Name, out string? name)) {
                        Name = name;
                    }
                } else if (Data.PalData.ContainsKey(Name[(Name.IndexOf('_') + 1)..])) {
                    Name = Name[(Name.IndexOf('_') + 1)..];
                }
            }
        }
    }
    /// <summary>The path of the character's icon file, from <see cref="Data.PalIcon"/>.</summary>
    public string IconPath => Data.PalIcon[Name];
    /// <summary>
    /// Whether <see cref="IsBoss"/> can be switched: the character is a pal without a <c>GYM_</c>, <c>RAID_</c> or
    /// <c>PREDATOR_</c> prefix, and the matching boss or non-boss character exists.
    /// </summary>
    public bool BossChangeable => Data.PalData[Name].IsPal
        && !Name.StartsWith("GYM_", StringComparison.OrdinalIgnoreCase)
        && !Name.StartsWith("RAID_", StringComparison.OrdinalIgnoreCase)
        && !Name.StartsWith("PREDATOR_", StringComparison.OrdinalIgnoreCase)
        && (IsBoss && Data.PalData.ContainsKey(Name[(Name.IndexOf('_') + 1)..])
            || !IsBoss && Data.BossName.ContainsKey(Name));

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

    /// <inheritdoc/>
    public override string ToString() => SimpleName;
}