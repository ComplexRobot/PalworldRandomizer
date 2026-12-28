using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace PalworldRandomizer.Core.Randomizer;

/// <summary>
/// The group of each area and each character of a loaded game. A group has the name of the setting that switches it,
/// such as <see cref="SettingNames.RandomizeField"/> or <see cref="SettingNames.SpawnPals"/>, and every area and every
/// character belongs to exactly one.
/// </summary>
public sealed class MemberGroups {
    /// <summary>The characters of each group, in the order in which a run adds them to its spawn groups.</summary>
    private readonly ILookup<string, string> _characters;

    /// <summary>
    /// The group of each character by its internal name, with case ignored. The placeholder <c>RowName</c> is no
    /// character.
    /// </summary>
    public IReadOnlyDictionary<string, string> CharacterGroups { get; }

    /// <summary>
    /// Sorts the characters of <paramref name="data"/> into their groups. A character that several of the
    /// <see cref="CharacterLists"/> name belongs to the first of them, and a name that the game lacks to none.
    /// </summary>
    public MemberGroups(Data data) {
        List<(string Name, string Group)> characters = [.. CharacterLists(data)
            .SelectMany(list => list.Names.Select(name => (Name: name, list.Group)))
            .Where(character => data.PalData.ContainsKey(character.Name))
            .DistinctBy(character => character.Name, StringComparer.OrdinalIgnoreCase)];
        CharacterGroups = characters.ToDictionary(character => character.Name, character => character.Group,
            StringComparer.OrdinalIgnoreCase);
        _characters = characters.ToLookup(character => character.Group, character => character.Name);
    }

    /// <summary>
    /// The characters of <paramref name="group"/>, in the order in which a run adds them to its spawn groups. The
    /// draws of a run depend on this order.
    /// </summary>
    public IEnumerable<string> CharactersOf(string group) => _characters[group];

    /// <summary>
    /// The group of <paramref name="area"/>: Global Spawns comes first, then Solo Spawns, then the kind of the area.
    /// </summary>
    public static string GroupOf(AreaData area) => area switch {
        { IsAllArea: true } => SettingNames.RandomizeAllArea,
        { IsSingleSpawn: true } => SettingNames.RandomizeSingleSpawns,
        { IsCage: true } => SettingNames.RandomizeCages,
        { IsEgg: true } => SettingNames.RandomizeEggs,
        { IsFieldBoss: true } => SettingNames.RandomizeFieldBosses,
        { IsDungeonBoss: true } => SettingNames.RandomizeDungeonBosses,
        { IsDungeon: true } => SettingNames.RandomizeDungeons,
        _ => SettingNames.RandomizeField,
    };

    /// <summary>
    /// The names that each group claims. The last group claims every character, so it gets those that no other group
    /// claims.
    /// </summary>
    private static IEnumerable<(string Group, IEnumerable<string> Names)> CharacterLists(Data data) => [
        (SettingNames.SpawnPals, data.PalList),
        (SettingNames.SpawnAlphas, data.PalList.Where(data.BossName.ContainsKey).Select(name => data.BossName[name])),
        (SettingNames.SpawnTerraria, data.TerrariaMonsters),
        (SettingNames.SpawnTerrariaBosses, data.TerrariaMonstersBosses),
        (SettingNames.SpawnTowerBosses, data.TowerBossNames.Concat(data.TowerNonBossNames)),
        (SettingNames.SpawnRaidBosses, data.RaidBossNames),
        (SettingNames.SpawnPredators, data.PredatorNames),
        (SettingNames.SpawnHumanBosses, data.HumanBossNames),
        (SettingNames.SpawnTowerHumans, data.TowerHumanNames),
        (SettingNames.SpawnPolicePals, data.PolicePalNames),
        (SettingNames.SpawnHumans, CharacterNames.Humans),
        (SettingNames.SpawnPolice, CharacterNames.Police),
        (SettingNames.SpawnGuards, CharacterNames.Guards),
        (SettingNames.SpawnTraders, CharacterNames.Traders),
        (SettingNames.SpawnPalTraders, CharacterNames.PalTraders),
        (SettingNames.SpawnSpecial, CharacterNames.SpecialHumans),
        (SettingNames.SpawnUselessHumans, CharacterNames.UselessHumans),
        (SettingNames.SpawnVillagers, CharacterNames.Villagers),
        (SettingNames.SpawnAdditionalSymbols, data.PalData.Keys.Where(name => name != UnrealNames.RowName)),
    ];
}