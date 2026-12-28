using System.Collections.ObjectModel;
using System.IO;
using System.Runtime.InteropServices;
using PalworldRandomizer.Core.PalworldDefinitions;

namespace PalworldRandomizer.Core.Randomizer.PalSpawn;

/// <summary>
/// A spawn table: the spawn entries of one pal spawner, cage or egg spawner, with their average levels and flags that
/// describe the kind of area.
/// </summary>
/// <param name="spawnEntries">The initial <see cref="SpawnEntries"/>.</param>
/// <param name="name">The initial <see cref="Filename"/>.</param>
public class AreaData(List<SpawnEntry> spawnEntries, string name) {
    /// <summary>
    /// All spawn entries of the area. <see cref="SpawnEntriesView"/> holds the first <see cref="EntriesToShow"/> of
    /// them.
    /// </summary>
    public List<SpawnEntry> SpawnEntries { get; set; } = spawnEntries;
    /// <summary>The filename used for the area. (Usually BP_&lt;...&gt;.uasset)</summary>
    public string Filename { get; set; } = name;
    /// <summary>The average minimum level among all spawns in the area.</summary>
    public int MinLevel { get; set; } = 0;
    /// <summary>The average maximum level among all spawns in the area.</summary>
    public int MaxLevel { get; set; } = 0;
    /// <summary>The average minimum level among all nighttime spawns in the area.</summary>
    public int MinLevelNight { get; set; } = 0;
    /// <summary>The average maximum level among all nighttime spawns in the area.</summary>
    public int MaxLevelNight { get; set; } = 0;
    /// <summary><see langword="true"/> if the area has been changed from the original vanilla area.</summary>
    public bool Modified { get; set; } = false;
    /// <summary>The type of area. Pal spawner, egg, cage, etc.</summary>
    public AreaType AreaType { get; set; } = AreaType.Undefined;
    /// <summary>
    /// The kind of the pal spawner in the game files. A cage and an egg have none. A clone for added bosses keeps the
    /// kind of its area, although its <see cref="IsBoss"/> is set.
    /// </summary>
    public SpawnerKind Kind { get; private set; } = SpawnerKind.None;
    /// <summary>The <see cref="Kind"/> is an overworld spawner of a boss.</summary>
    public bool IsFieldBoss => Kind is SpawnerKind.FieldBoss;
    /// <summary>The <see cref="Kind"/> is a dungeon spawner of a boss.</summary>
    public bool IsDungeonBoss => Kind is SpawnerKind.DungeonBoss;
    /// <summary>The <see cref="Kind"/> is a dungeon spawner without a boss.</summary>
    public bool IsDungeon => Kind is SpawnerKind.Dungeon;
    /// <summary>The <see cref="Kind"/> is an overworld spawner without a boss.</summary>
    public bool IsField => Kind is SpawnerKind.Field;
    /// <summary>The area is a boss spawn of any kind.</summary>
    public bool IsBoss { get; set; } = false;
    /// <summary>The area is a dungeon spawn of any kind.</summary>
    public bool IsInDungeon { get; private set; } = false;
    /// <summary>The area is a pal spawn of any kind.</summary>
    public bool IsPal => AreaType is AreaType.Pal;
    /// <summary>The area is a cage spawn in an enemy camp.</summary>
    public bool IsCage => AreaType is AreaType.Cage;
    /// <summary>The area is an overworld egg spawn.</summary>
    public bool IsEgg => AreaType is AreaType.Egg;
    /// <summary>Named "allarea" - contains spawn points all over the map.</summary>
    public bool IsAllArea { get; set; } = false;
    /// <summary>The spawn list contains only humans.</summary>
    public bool IsOnlyHumans { get; set; } = false;
    /// <summary>Contains only a single spawn group or species.</summary>
    public bool IsSingleSpawn { get; set; } = false;
    /// <summary>The respawn time for an egg spawn in minutes.</summary>
    public float EggRespawnTime { get; set; } = 0;
    /// <summary>Unknown.</summary>
    public float EggLotteryCooldown { get; set; } = 0;

    /// <summary>The entries exposed by <see cref="SpawnEntriesView"/>.</summary>
    private readonly ObservableList<SpawnEntry> _virtualEntries = [];

    /// <summary>
    /// Sets <see cref="IsBoss"/> and <see cref="IsInDungeon"/> of a pal spawner, and the <see cref="Kind"/> that
    /// follows from both.
    /// </summary>
    public void SetSpawnerKind(bool isBoss, bool isInDungeon) {
        IsBoss = isBoss;
        IsInDungeon = isInDungeon;
        Kind = (isBoss, isInDungeon) switch {
            (true, true) => SpawnerKind.DungeonBoss,
            (true, false) => SpawnerKind.FieldBoss,
            (false, true) => SpawnerKind.Dungeon,
            (false, false) => SpawnerKind.Field,
        };
    }

    /// <summary>
    /// Make a deep-copy clone of the area.
    /// </summary>
    public AreaData Clone() => new([], Filename) {
        MinLevel = MinLevel,
        MaxLevel = MaxLevel,
        MinLevelNight = MinLevelNight,
        MaxLevelNight = MaxLevelNight,
        Modified = Modified,
        AreaType = AreaType,
        Kind = Kind,
        IsBoss = IsBoss,
        IsInDungeon = IsInDungeon,
        IsAllArea = IsAllArea,
        IsOnlyHumans = IsOnlyHumans,
        IsSingleSpawn = IsSingleSpawn,
        EggRespawnTime = EggRespawnTime,
        EggLotteryCooldown = EggLotteryCooldown,
        SpawnEntries = SpawnEntries.ConvertAll(entry => entry.Clone()),
    };

    /// <summary>
    /// The number of entries in <see cref="SpawnEntriesView"/>. Setting a larger value appends the next entries of
    /// <see cref="SpawnEntries"/>, up to its count; setting a smaller value removes entries from the end of the view.
    /// </summary>
    public int EntriesToShow {
        get => _virtualEntries.Count;
        set {
            if (value == 0) {
                _virtualEntries.Clear();
            } else if (value > _virtualEntries.Count) {
                foreach (SpawnEntry entry in CollectionsMarshal.AsSpan(SpawnEntries)
                    .Slice(_virtualEntries.Count,
                        Math.Min(value - _virtualEntries.Count, SpawnEntries.Count - _virtualEntries.Count))) {
                    _virtualEntries.Add(entry);
                }
            } else if (value < _virtualEntries.Count) {
                while (_virtualEntries.Count > value) {
                    _virtualEntries.RemoveAt(_virtualEntries.Count - 1);
                }
            }
        }
    }
    /// <summary>
    /// Inserts <paramref name="spawnEntry"/> into <see cref="SpawnEntries"/> at <paramref name="index"/>, and into
    /// <see cref="SpawnEntriesView"/> when <paramref name="index"/> is not greater than <see cref="EntriesToShow"/>.
    /// </summary>
    public void Insert(int index, SpawnEntry spawnEntry) {
        SpawnEntries.Insert(index, spawnEntry);

        if (EntriesToShow >= index) {
            _virtualEntries.Insert(index, spawnEntry);
        }
    }
    /// <summary>
    /// Removes the entry at <paramref name="index"/> from <see cref="SpawnEntries"/>, and from
    /// <see cref="SpawnEntriesView"/> when <paramref name="index"/> is less than <see cref="EntriesToShow"/>.
    /// </summary>
    public void RemoveAt(int index) {
        SpawnEntries.RemoveAt(index);

        if (EntriesToShow > index) {
            _virtualEntries.RemoveAt(index);
        }
    }
    /// <summary>Removes every entry from <see cref="SpawnEntries"/> and <see cref="SpawnEntriesView"/>.</summary>
    public void Clear() {
        SpawnEntries.Clear();
        _virtualEntries.Clear();
    }
    /// <summary>
    /// The capacity of the list behind <see cref="SpawnEntriesView"/>. Setting a value below the current capacity
    /// does nothing.
    /// </summary>
    public int VirtualCapacity {
        get => _virtualEntries.List.Capacity;
        set {
            if (VirtualCapacity < value) {
                _virtualEntries.List.Capacity = value;
            }
        }
    }
    /// <summary>The number of entries in <see cref="SpawnEntries"/>.</summary>
    public int Count => SpawnEntries.Count;
    /// <summary>
    /// Observable collection of the first <see cref="EntriesToShow"/> entries of <see cref="SpawnEntries"/>.
    /// </summary>
    public ObservableCollection<SpawnEntry> SpawnEntriesView => _virtualEntries;
    /// <summary><see cref="SimpleName"/>, followed by <c>*</c> when the area is <see cref="Modified"/>.</summary>
    public string Name => SimpleName + (Modified ? "*" : "");
    /// <summary><see cref="Filename"/> without its extension.</summary>
    public string FileNameWithoutExtension => Path.GetFileNameWithoutExtension(Filename);
    /// <summary>The key of the area in <see cref="Data.AreaData"/>.</summary>
    public string Key => IsCage ? SimpleName : Filename;
    /// <summary>Filename simplified for the UI.</summary>
    public string SimpleName => AreaType switch {
        AreaType.Cage => $"Cage:{Filename}",
        AreaType.Egg => FileNameWithoutExtension[NameAffixes.EggSpawnerPrefix.Length..],
        AreaType.Pal => FileNameWithoutExtension[NameAffixes.PalSpawnerSheetsPrefix.Length..],
        var x => throw new Exception($"Unhandled area type '{x}'"),
    };
    /// <inheritdoc/>
    public override string ToString() => Name;

    /// <summary>
    /// Compares two areas for sorting. Modified areas come first. Among the rest, egg areas go after the others, then
    /// cage areas, each rule applying only when the earlier ones tie. Remaining ties are ordered by
    /// <see cref="AreaData.Filename"/>.
    /// </summary>
    public static int AreaSortFunc(AreaData first, AreaData second) {
        if (first.Modified != second.Modified) {
            return (second.Modified ? 1 : 0) - (first.Modified ? 1 : 0);
        }

        if (first.IsEgg != second.IsEgg) {
            return (first.IsEgg ? 1 : 0) - (second.IsEgg ? 1 : 0);
        }

        if (first.IsCage != second.IsCage) {
            return (first.IsCage ? 1 : 0) - (second.IsCage ? 1 : 0);
        }

        return string.Compare(first.Filename, second.Filename);
    }

    /// <summary>An <see cref="ObservableCollection{T}"/> that exposes its backing list.</summary>
    public class ObservableList<T> : ObservableCollection<T> {
        /// <summary>The backing list. Changes made through it raise no change notifications.</summary>
        public List<T> List => (List<T>)Items;
    }
}