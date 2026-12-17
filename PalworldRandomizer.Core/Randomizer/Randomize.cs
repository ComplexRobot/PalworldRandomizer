using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using CUE4Parse.Utils;
using Newtonsoft.Json;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer.PalSpawn;
using PalworldRandomizer.Core.Serializer;

namespace PalworldRandomizer.Core.Randomizer;

/// <summary>
/// Generates randomized spawn areas from the options in a <see cref="SettingValues"/> and returns them, saves CSV
/// backups of an area list and reads the newest backup back.
/// </summary>
/// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
/// <param name="settings">The randomizer options.</param>
/// <param name="outputLog">Whether to write the output log to Palworld-Randomizer-Log.txt.</param>
/// <param name="autoSaveGenerationData">Whether to write the area list as CSV and the form options as JSON to the
/// app data <c>Log</c> folder.</param>
public sealed class Randomize(Data data, SettingValues settings, bool outputLog, bool autoSaveGenerationData) {
    /// <summary>
    /// Non-boss spawn groups that randomization can draw from, keyed by species name. Filled by
    /// <see cref="GenerateSpawnLists"/>.
    /// </summary>
    private Dictionary<string, SpawnEntry> _basicSpawns = [];
    /// <summary>
    /// Boss spawn groups that randomization can draw from, keyed by boss name. Filled by
    /// <see cref="GenerateSpawnLists"/>.
    /// </summary>
    private Dictionary<string, SpawnEntry> _bossSpawns = [];
    /// <summary>
    /// Human spawn groups (humans, police, guards, traders, villagers and other enabled kinds) that randomization can
    /// draw from. Filled by <see cref="GenerateSpawnLists"/>.
    /// </summary>
    private List<SpawnEntry> _humanSpawns = [];
    /// <summary>
    /// Minimum level given to the boss of a boss group that has adds. <see cref="GenerateSpawnLists"/> sets it to 99,
    /// so the add levels act as a percentage of the boss level when levels are generated.
    /// </summary>
    private int _minBossLevel = 4;
    /// <summary>
    /// Maximum level given to the boss of a boss group that has adds. <see cref="GenerateSpawnLists"/> sets it to 101.
    /// </summary>
    private int _maxBossLevel = 8;
    /// <summary>
    /// Minimum level given to the adds of a boss group: the form's boss add level minus 1, at least 0. Set by
    /// <see cref="GenerateSpawnLists"/>.
    /// </summary>
    private int _minAddLevel = 2;
    /// <summary>
    /// Maximum level given to the adds of a boss group: the form's boss add level plus 1, at least 2. Set by
    /// <see cref="GenerateSpawnLists"/>.
    /// </summary>
    private int _maxAddLevel = 6;
    /// <summary>
    /// The text of the output log, which starts with the random seed. Set only when <c>outputLog</c> is set.
    /// </summary>
    private StringBuilder _outputLogBuilder = null!;
    /// <summary>
    /// The number of spawn group members written to the output log, summed over all areas.
    /// </summary>
    private int _totalSpeciesCount;
    /// <summary>
    /// With global swap, maps the first species name of a vanilla spawn group to the group that replaces it. The group
    /// is drawn where the name first comes up and kept for later areas, but an egg, or a cage when caged humans are not
    /// allowed, replaces a stored group whose first species is no pal with a new draw.
    /// </summary>
    private Dictionary<string, SpawnEntry> _swapMap = null!;
    /// <summary>
    /// The non-boss and human spawn groups that draws for non-boss areas refill from. The vanilla, cage and egg
    /// filters replace it per area.
    /// </summary>
    private List<SpawnEntry> _basicSpawnsOriginal = null!;
    /// <summary>
    /// The boss spawn groups that draws for boss areas refill from. The vanilla and egg filters replace it per area.
    /// </summary>
    private List<SpawnEntry> _bossSpawnsOriginal = null!;
    /// <summary>
    /// The non-boss spawn groups not drawn yet. A draw removes its group, and an empty list is refilled from
    /// <see cref="_basicSpawnsOriginal"/>.
    /// </summary>
    private List<SpawnEntry> _basicSpawnsCurrent = null!;
    /// <summary>
    /// The boss spawn groups not drawn yet. A draw removes its group, and an empty list is refilled from
    /// <see cref="_bossSpawnsOriginal"/>.
    /// </summary>
    private List<SpawnEntry> _bossSpawnsCurrent = null!;
    /// <summary>
    /// The non-boss spawn groups as filtered before the first area. The vanilla, cage and egg filters start from a
    /// copy of it.
    /// </summary>
    private List<SpawnEntry> _basicSpawnsOriginalBackup = null!;
    /// <summary>
    /// The boss spawn groups as filtered before the first area. The vanilla and egg filters start from a copy of it.
    /// </summary>
    private List<SpawnEntry> _bossSpawnsOriginalBackup = null!;
    /// <summary>
    /// Every species name the form's spawn options allow, with the quest and invader variants of those names. With no
    /// randomization, the spawns of other species are removed from the areas.
    /// </summary>
    private HashSet<string> _allowedNames = null!;
    /// <summary>
    /// The random number generator seeded with the form's seed, from which every draw of the run comes.
    /// </summary>
    private Random _random = null!;
    /// <summary>
    /// A copy of all areas, which the run changes, sorts and returns.
    /// </summary>
    private List<AreaData> _areaList = null!;
    /// <summary>
    /// The areas the form selects for randomization, plus a copy with a leading <c>~</c> of each area that gets
    /// bosses everywhere, sorted in the order they are randomized.
    /// </summary>
    private List<AreaData> _subList = null!;
    /// <summary>
    /// Whether the spawn groups are spread over the areas of each kind by rarity after all areas are drawn. Levels
    /// and weights are then processed after that step instead of per area.
    /// </summary>
    private bool _equalizeAreaRarity;
    /// <summary>
    /// The number of non-boss species that do not pass <see cref="Rarity8Up"/> that random groups received, for the
    /// 8-up sanity check.
    /// </summary>
    private int _palsAdded;
    /// <summary>
    /// The number of non-boss species that pass <see cref="Rarity8Up"/> that random groups received, for the 8-up
    /// sanity check.
    /// </summary>
    private int _pals8UpAdded;
    /// <summary>
    /// The number of boss species that do not pass <see cref="Rarity8Up"/> that random groups received, for the 8-up
    /// sanity check.
    /// </summary>
    private int _bossesAdded;
    /// <summary>
    /// The number of boss species that pass <see cref="Rarity8Up"/> that random groups received, for the 8-up
    /// sanity check.
    /// </summary>
    private int _bosses8UpAdded;
    /// <summary>
    /// The smallest size of a random group in a non-boss area: the form's group minimum, at least 1.
    /// </summary>
    private int _minGroup;
    /// <summary>
    /// The largest size of a random group in a non-boss area: the form's group maximum, at least
    /// <see cref="_minGroup"/>.
    /// </summary>
    private int _maxGroup;
    /// <summary>
    /// The smallest size of a random group in a boss area: the form's boss group minimum, at least 1.
    /// </summary>
    private int _minGroupBoss;
    /// <summary>
    /// The largest size of a random group in a boss area: the form's boss group maximum, at least
    /// <see cref="_minGroupBoss"/>.
    /// </summary>
    private int _maxGroupBoss;
    /// <summary>
    /// The number of groups each randomized area gets with a custom groups count: the form's spawn list size, at
    /// least 1.
    /// </summary>
    private int _spawnListSize;
    /// <summary>
    /// The share of an area's spawn weight that the randomized groups get when the vanilla groups are added to the
    /// area: the form's percentage clamped to 1 to 99, as a fraction.
    /// </summary>
    private double _vanillaPlusChance;
    /// <summary>
    /// The level multiplier for non-boss spawns in overworld areas: the form's percentage as a fraction, at least 0.
    /// </summary>
    private float _fieldLevel;
    /// <summary>
    /// The level multiplier for non-boss spawns in dungeon areas: the form's percentage as a fraction, at least 0.
    /// </summary>
    private float _dungeonLevel;
    /// <summary>
    /// The level multiplier for bosses in overworld areas: the form's percentage as a fraction, at least 0.
    /// </summary>
    private float _fieldBossLevel;
    /// <summary>
    /// The level multiplier for bosses in dungeon areas: the form's percentage as a fraction, at least 0.
    /// </summary>
    private float _dungeonBossLevel;
    /// <summary>
    /// The level multiplier for spawns whose name starts with <c>PREDATOR_</c>: the form's percentage as a fraction,
    /// at least 0.
    /// </summary>
    private float _predatorLevel;
    /// <summary>
    /// The level multiplier for caged spawns: the form's percentage as a fraction, at least 0.
    /// </summary>
    private float _cageLevel;
    /// <summary>
    /// The highest level a spawn gets: the form's level cap, at least 1, when the cap is on, and 80 otherwise.
    /// </summary>
    private int _levelCap;
    /// <summary>
    /// The lowest level with the random level scale mode: the form's value clamped to 1 to
    /// <see cref="_levelCap"/>.
    /// </summary>
    private int _randomLevelMin;
    /// <summary>
    /// The highest level with the random level scale mode: the form's value clamped to
    /// <see cref="_randomLevelMin"/> to <see cref="_levelCap"/>.
    /// </summary>
    private int _randomLevelMax;
    /// <summary>
    /// The minimum level of Pals of rarity 6 or 7 when rare Pals get a minimum level: the form's value clamped to 1
    /// to <see cref="_levelCap"/>.
    /// </summary>
    private int _rarity67MinLevel;
    /// <summary>
    /// The minimum level of Pals of rarity 8 or more when rare Pals get a minimum level: the form's value clamped to
    /// 1 to <see cref="_levelCap"/>.
    /// </summary>
    private int _rarity8UpMinLevel;
    /// <summary>
    /// The share of the spawn weight of an overworld area that the added boss groups get: the form's percentage
    /// clamped to 1 to 100, as a fraction.
    /// </summary>
    private double _bossesEverywhereChance;
    /// <summary>
    /// The share of the spawn weight of a dungeon area that the added boss groups get: the form's percentage
    /// clamped to 1 to 100, as a fraction.
    /// </summary>
    private double _bossesEverywhereDungeonsChance;
    /// <summary>
    /// The share of the spawn weight of an egg that the added boss groups get: the form's percentage clamped to 1 to
    /// 100, as a fraction.
    /// </summary>
    private double _bossEggsChance;
    /// <summary>
    /// The lowest random group weight with random weights: the form's value, at least 1.
    /// </summary>
    private int _weightUniformMin;
    /// <summary>
    /// The highest random group weight with random weights: the form's value, at least
    /// <see cref="_weightUniformMin"/>.
    /// </summary>
    private int _weightUniformMax;
    /// <summary>
    /// The rarity given to humans that are not bosses: the form's value clamped to 1 to 20.
    /// </summary>
    private int _humanRarity;
    /// <summary>
    /// The rarity given to human bosses: the form's value clamped to 1 to 20.
    /// </summary>
    private int _humanBossRarity;
    /// <summary>
    /// The highest rarity of the first member of a group that cages allow: the form's value clamped to 1 to 20.
    /// </summary>
    private int _maxCageRarity;
    /// <summary>
    /// The weight multiplier for humans whose AI response is not <c>Kill_All</c>: the form's percentage as a
    /// fraction, at least 0.
    /// </summary>
    private float _humanWeight;
    /// <summary>
    /// The weight multiplier for humans whose AI response is <c>Kill_All</c>: the form's percentage as a fraction,
    /// at least 0.
    /// </summary>
    private float _humanWeightAggro;
    /// <summary>
    /// The weight multiplier for night-only groups: the form's value, at least 0.
    /// </summary>
    private double _weightNightOnly;
    /// <summary>
    /// The lowest count of each member of a new group before the count multiplier: the form's value, at least 0.
    /// </summary>
    private int _baseCountMin;
    /// <summary>
    /// The highest count of each member of a new group before the count multiplier: the form's value, at least 1
    /// and at least <see cref="_baseCountMin"/>.
    /// </summary>
    private int _baseCountMax;
    /// <summary>
    /// The count multiplier for non-boss spawns in overworld areas: the form's percentage as a fraction, at least 0.
    /// </summary>
    private float _fieldCount;
    /// <summary>
    /// The count multiplier for non-boss spawns in dungeon areas: the form's percentage as a fraction, at least 0.
    /// </summary>
    private float _dungeonCount;
    /// <summary>
    /// The count multiplier for bosses in overworld areas: the form's percentage as a fraction, at least 0.
    /// </summary>
    private float _fieldBossCount;
    /// <summary>
    /// The count multiplier for bosses in dungeon areas: the form's percentage as a fraction, at least 0.
    /// </summary>
    private float _dungeonBossCount;
    /// <summary>
    /// The count multiplier for spawns whose name starts with <c>PREDATOR_</c>: the form's percentage as a fraction,
    /// at least 0.
    /// </summary>
    private float _predatorCount;
    /// <summary>
    /// The lowest count of a non-boss member after the count multiplier, for every member but the first: the form's
    /// value, at least 0.
    /// </summary>
    private int _countClampMin;
    /// <summary>
    /// The highest count of a non-boss member after the count multiplier, for every member but the first: the
    /// form's value, at least 1 and at least <see cref="_countClampMin"/>.
    /// </summary>
    private int _countClampMax;
    /// <summary>
    /// The lowest count of the first member of a group when it is not a boss: the form's value, at least 0.
    /// </summary>
    private int _countClampFirstMin;
    /// <summary>
    /// The highest count of the first member of a group when it is not a boss: the form's value, at least 1 and at
    /// least <see cref="_countClampFirstMin"/>.
    /// </summary>
    private int _countClampFirstMax;
    /// <summary>
    /// The lowest count of a boss member after the count multiplier, for every member but the first: the form's
    /// value, at least 0.
    /// </summary>
    private int _countClampBossMin;
    /// <summary>
    /// The highest count of a boss member after the count multiplier, for every member but the first: the form's
    /// value, at least 1 and at least <see cref="_countClampBossMin"/>.
    /// </summary>
    private int _countClampBossMax;
    /// <summary>
    /// The lowest count of the first member of a group when it is a boss: the form's value, at least 0.
    /// </summary>
    private int _countClampFirstBossMin;
    /// <summary>
    /// The highest count of the first member of a group when it is a boss: the form's value, at least 1 and at least
    /// <see cref="_countClampFirstBossMin"/>.
    /// </summary>
    private int _countClampFirstBossMax;
    /// <summary>
    /// The respawn time in minutes that eggs get: the form's egg respawn time.
    /// </summary>
    private float _eggRespawnTime;

    /// <summary>
    /// Refills <see cref="_basicSpawns"/>, <see cref="_bossSpawns"/> and <see cref="_humanSpawns"/> with the spawn
    /// groups the form allows, and sets the boss and add level fields. With vanilla grouping, groups and counts are
    /// taken from the vanilla spawn data; with random grouping, each allowed species gets a single-species group.
    /// </summary>
    private void GenerateSpawnLists() {
        _minBossLevel = 100 - 1;
        _maxBossLevel = 100 + 1;
        _minAddLevel = Math.Max(1, settings.Int(SettingNames.BossAddLevel)) - 1;
        _maxAddLevel = Math.Max(1, settings.Int(SettingNames.BossAddLevel)) + 1;
        _basicSpawns = [];
        _bossSpawns = [];
        _humanSpawns = [];

        if (settings.Bool(SettingNames.GroupVanilla)) {
            IEnumerable<string> palList = [
                .. settings.Bool(SettingNames.SpawnPals) || settings.Bool(SettingNames.SpawnAlphas) ? data.PalList : [],
                .. settings.Bool(SettingNames.SpawnTerraria) || settings.Bool(SettingNames.SpawnTerrariaBosses)
                    ? data.TerrariaMonsters : []
            ];

            foreach (string key in palList) {
                bool isTerraria = key.Contains(CharacterNames.TerrariaWord);
                bool spawnBasicPal = settings.Bool(SettingNames.SpawnPals) && !isTerraria
                    || settings.Bool(SettingNames.SpawnTerraria) && isTerraria;

                AddBasicEntry(key, spawnBasicPal);

                AddBossEntry(key, isTerraria, spawnBasicPal);
            }

            AddSoloHumans();

            AddGroupedHumans();

            AddVanillaAdditions();
        } else if (settings.Bool(SettingNames.GroupRandom)) {
            AddRandomAdditions();
        }

        AddSpecialAdditions();
    }

    /// <summary>
    /// When <paramref name="spawnBasicPal"/> is set, adds the basic entry of <paramref name="key"/> to
    /// <see cref="_basicSpawns"/>. Its counts come from the species' vanilla solo entries, else from its vanilla
    /// groups, else from the solo entries of the base name before the first <c>_</c> of the key.
    /// </summary>
    private void AddBasicEntry(string key, bool spawnBasicPal) {
        if (spawnBasicPal) {
            SpawnEntry basicEntry = new();
            _basicSpawns.Add(key, basicEntry);

            if (data.SoloEntries.TryGetValue(key, out List<SpawnEntry>? soloValue)) {
                SpawnData spawnData = new() { Name = key };
                basicEntry.SpawnList.Add(spawnData);
                int minCount = 1;
                int maxCount = 1;

                foreach (SpawnEntry spawnEntry in soloValue) {
                    minCount = Math.Max(minCount, spawnEntry.SpawnList[0].MinCount);
                    maxCount = Math.Max(maxCount, spawnEntry.SpawnList[0].MaxCount);
                }

                spawnData.MinCount = minCount;
                spawnData.MaxCount = maxCount;
            } else if (data.GroupEntries.Exists(entry =>
                entry.SpawnList.Exists(spawnData => spawnData.Name == key))) {
                FindGroupCounts(key, basicEntry);
            } else {
                SpawnData spawnData = new() { Name = key };
                basicEntry.SpawnList.Add(spawnData);

                CopyBaseNameCounts(key, spawnData);
            }
        }
    }

    /// <summary>
    /// For each vanilla group led by <paramref name="key"/> whose summed counts are above zero, sets the spawn list of
    /// <paramref name="basicEntry"/> to that group's spawn list, shared and not copied. The last such group stays.
    /// </summary>
    private void FindGroupCounts(string key, SpawnEntry basicEntry) {
        foreach (SpawnEntry spawnEntry in data.GroupEntries) {
            int palCount = 0;

            if (spawnEntry.SpawnList[0].Name == key) {
                int currentCount = 0;

                foreach (SpawnData currentData in spawnEntry.SpawnList) {
                    currentCount += currentData.MinCount + currentData.MaxCount;
                }

                if (currentCount > palCount) {
                    basicEntry.SpawnList = spawnEntry.SpawnList; // shallow copy
                }
            }
        }
    }

    /// <summary>
    /// When <paramref name="key"/> holds a <c>_</c>, copies the counts of the first vanilla solo entry of the name
    /// before it into <paramref name="spawnData"/>, if there is one.
    /// </summary>
    private void CopyBaseNameCounts(string key, SpawnData spawnData) {
        if (key.Contains('_')) {
            string baseName = key[..key.IndexOf('_')];

            if (data.SoloEntries.TryGetValue(baseName, out List<SpawnEntry>? soloValue2)) {
                spawnData.MinCount = soloValue2[0].SpawnList[0].MinCount;
                spawnData.MaxCount = soloValue2[0].SpawnList[0].MaxCount;
            }
        }
    }

    /// <summary>
    /// When the form allows the alpha of <paramref name="key"/>, adds the boss entry of its boss name to
    /// <see cref="_bossSpawns"/>, built from the vanilla boss groups, else from the boss of the base name. A boss entry
    /// still without adds gets adds of <paramref name="key"/> at the add levels and its boss the boss levels, when the
    /// basic entry of <paramref name="key"/> was added and spawns more than one or the species' rarity is below 6.
    /// Skips <c>BlackCentaur</c> and <c>WhiteDeer</c>.
    /// </summary>
    private void AddBossEntry(string key, bool isTerraria, bool spawnBasicPal) {
        if (settings.Bool(SettingNames.SpawnAlphas) && !isTerraria || settings.Bool(SettingNames.SpawnTerrariaBosses)
            && isTerraria) {
            // TODO: Make this dynamic
            // Skip Necromus since it is included with Paladius
            // + Celesdir is included with Celesdir Noct
            if (key is CharacterNames.BlackCentaur or CharacterNames.WhiteDeer) {
                return;
            }

            // Problem here if there are ever vanilla bosses with no non-boss counterpart
            if (data.BossName.TryGetValue(key, out string? bossKey)) {
                SpawnEntry bossEntry = new();
                _bossSpawns.Add(bossKey, bossEntry);

                if (data.BossEntries.TryGetValue(bossKey, out List<SpawnEntry>? value)) {
                    bossEntry.SpawnList.AddRange(value
                        .MaxBy(spawnEntry => spawnEntry.SpawnList.Sum(x => x.MinCount + x.MaxCount))!
                        .SpawnList.ConvertAll(x => x.Clone()));
                } else {
                    SpawnData bossData = new() { Name = bossKey };
                    bossEntry.SpawnList.Add(bossData);

                    AddBossFromBase(key, bossKey, bossEntry, bossData);
                }

                if (bossEntry.SpawnList.Count == 1 && spawnBasicPal
                    && (_basicSpawns[key].SpawnList[0].MaxCount > 1 || data.PalData[key].Rarity < 6)) {
                    bossEntry.SpawnList.Add(new() {
                        Name = key,
                        MinCount = Math.Max(2, _basicSpawns[key].SpawnList[0].MinCount),
                        MaxCount = Math.Max(2, _basicSpawns[key].SpawnList[0].MaxCount),
                        MinLevel = _minAddLevel,
                        MaxLevel = _maxAddLevel
                    });
                    bossEntry.SpawnList[0].MinLevel = _minBossLevel;
                    bossEntry.SpawnList[0].MaxLevel = _maxBossLevel;
                }
            }
        }
    }

    /// <summary>
    /// When <paramref name="bossKey"/> holds a <c>_</c> after its <c>BOSS_</c> prefix and the boss entry of the name
    /// before its last <c>_</c> has adds, gives <paramref name="bossEntry"/> adds of <paramref name="key"/> with that
    /// entry's add levels and counts, and gives <paramref name="bossData"/> that entry's boss levels.
    /// </summary>
    private void AddBossFromBase(string key, string bossKey, SpawnEntry bossEntry, SpawnData bossData) {
        if (bossKey[NameAffixes.BossPrefix.Length..].Contains('_')) {
            SpawnEntry baseEntry = _bossSpawns[bossKey[..bossKey.LastIndexOf('_')]];

            if (baseEntry.SpawnList.Count > 1) {
                bossEntry.SpawnList.Add(new() {
                    Name = key,
                    MinLevel = baseEntry.SpawnList[1].MinLevel,
                    MaxLevel = baseEntry.SpawnList[1].MaxLevel,
                    MinCount = baseEntry.SpawnList[1].MinCount,
                    MaxCount = baseEntry.SpawnList[1].MaxCount
                });
                bossData.MinLevel = baseEntry.SpawnList[0].MinLevel;
                bossData.MaxLevel = baseEntry.SpawnList[0].MaxLevel;
            }
        }
    }

    /// <summary>
    /// Adds to <see cref="_humanSpawns"/> a single-member group for each human or police species with vanilla solo
    /// entries that the form allows, with the counts of its last solo entry, each at least 1.
    /// </summary>
    private void AddSoloHumans() {
        foreach (KeyValuePair<string, List<SpawnEntry>> keyPair in data.SoloEntries) {
            if (!data.PalData[keyPair.Key].IsPal &&
                ((settings.Bool(SettingNames.SpawnHumans) && CharacterNames.Humans.Contains(keyPair.Key))
                || (settings.Bool(SettingNames.SpawnPolice) && CharacterNames.Police.Contains(keyPair.Key)))
                ) {
                SpawnData spawnData = new() { Name = keyPair.Key };
                _humanSpawns.Add(new() { SpawnList = [spawnData] });
                int minCount = 1;
                int maxCount = 1;

                foreach (SpawnEntry spawnEntry in keyPair.Value) {
                    spawnData.MinCount = Math.Max(minCount, spawnEntry.SpawnList[0].MinCount);
                    spawnData.MaxCount = Math.Max(maxCount, spawnEntry.SpawnList[0].MaxCount);
                }
            }
        }
    }

    /// <summary>
    /// Adds to <see cref="_humanSpawns"/> each vanilla group led by a human or police species that the form allows,
    /// shared and not copied, and drops each later group with the same member names, keeping the one with the highest
    /// summed counts.
    /// </summary>
    private void AddGroupedHumans() {
        List<SpawnEntry> groupEntriesCopy = [.. data.GroupEntries];

        for (int i = 0; i < groupEntriesCopy.Count; ++i) {
            SpawnEntry spawnEntry = groupEntriesCopy[i];

            if (!data.IsPal(spawnEntry.SpawnList[0]) &&
                ((settings.Bool(SettingNames.SpawnHumans)
                    && CharacterNames.Humans.Contains(spawnEntry.SpawnList[0].Name))
                || (settings.Bool(SettingNames.SpawnPolice)
                    && CharacterNames.Police.Contains(spawnEntry.SpawnList[0].Name)))
                ) {
                _humanSpawns.Add(spawnEntry); // shallow copy
                int humanCount = 0;

                foreach (SpawnData spawnData in spawnEntry.SpawnList) {
                    humanCount += spawnData.MinCount + spawnData.MaxCount;
                }

                MergeDuplicateGroups(groupEntriesCopy, spawnEntry, i, humanCount);
            }
        }
    }

    /// <summary>
    /// Removes from <paramref name="groupEntriesCopy"/>, after <paramref name="entryIndex"/>, each group with the same
    /// member names in the same order as <paramref name="spawnEntry"/>. When such a group's summed counts are above
    /// <paramref name="humanCount"/>, it replaces the last group of <see cref="_humanSpawns"/>, shared and not copied.
    /// </summary>
    private void MergeDuplicateGroups(List<SpawnEntry> groupEntriesCopy, SpawnEntry spawnEntry, int entryIndex,
        int humanCount) {
        for (int j = entryIndex + 1; j < groupEntriesCopy.Count;) {
            SpawnEntry spawnEntry2 = groupEntriesCopy[j];

            if (spawnEntry2.SpawnList.Count != spawnEntry.SpawnList.Count) {
                ++j;
                continue;
            }

            int currentCount = 0;

            if (((Func<bool>)(() => {
                for (int k = 0; k < spawnEntry.SpawnList.Count; ++k) {
                    if (spawnEntry.SpawnList[k].Name != spawnEntry2.SpawnList[k].Name) {
                        return false;
                    }

                    currentCount += spawnEntry2.SpawnList[k].MinCount + spawnEntry2.SpawnList[k].MaxCount;
                }

                return true;
            }))()) {
                if (currentCount > humanCount) {
                    _humanSpawns[^1] = spawnEntry2; // shallow copy
                    humanCount = currentCount;
                }

                groupEntriesCopy.RemoveAt(j);
            } else {
                ++j;
            }
        }
    }

    /// <summary>
    /// Adds to <see cref="_humanSpawns"/> a single-member group for each of <paramref name="names"/> that no group
    /// there holds yet, with counts that depend on the species' weapon.
    /// </summary>
    private void AddSimpleHumanSpawns(IEnumerable<string> names) =>
        _humanSpawns.AddRange(names
            .Where(name => !_humanSpawns.Exists(x => x.SpawnList.Exists(y => y.Name == name)))
            .Select(name =>
            data.PalData[name].Weapon switch {
                CharacterNames.FlameThrowerWeapon or CharacterNames.RocketLauncherWeapon
                    or CharacterNames.MissileLauncherWeapon or CharacterNames.GrenadeLauncherWeapon
                    => new SpawnEntry { SpawnList = [new(name, 1, 2)] },
                string n when n is CharacterNames.GatlingGunWeapon || name.Contains(CharacterNames.HeavyHumanWord)
                    => new SpawnEntry { SpawnList = [new(name)] },
                _ => new SpawnEntry { SpawnList = [new(name, 2, 3)] },
            }
        ));

    /// <summary>
    /// With vanilla grouping, adds a group for each police, guard and human species the form allows that no group in
    /// <see cref="_humanSpawns"/> holds yet, and the trader, pal trader, special, tower human, police pal and villager
    /// groups the form allows.
    /// </summary>
    private void AddVanillaAdditions() {
        if (settings.Bool(SettingNames.SpawnPolice)) {
            AddSimpleHumanSpawns(CharacterNames.Police);
        }

        if (settings.Bool(SettingNames.SpawnGuards)) {
            AddSimpleHumanSpawns(CharacterNames.Guards);
        }

        if (settings.Bool(SettingNames.SpawnHumans)) {
            AddSimpleHumanSpawns(CharacterNames.Humans);
        }

        if (settings.Bool(SettingNames.SpawnTraders)) {
            _humanSpawns.AddRange(CharacterNames.Traders.Select(name => new SpawnEntry { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnPalTraders)) {
            _humanSpawns.AddRange(CharacterNames.PalTraders.Select(name => new SpawnEntry { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnSpecial)) {
            _humanSpawns.AddRange(CharacterNames.SpecialHumans
                .Select(name => new SpawnEntry { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnTowerHumans)) {
            _humanSpawns.AddRange(data.TowerHumanNames.Select(name => new SpawnEntry { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnPolicePals)) {
            data.PolicePalNames.ForEach(name => _basicSpawns.Add(name, new() { SpawnList = [new(name, 1, 3)] }));
        }

        if (settings.Bool(SettingNames.SpawnVillagers)) {
            _humanSpawns.AddRange(CharacterNames.Villagers
                .Select(name => new SpawnEntry { SpawnList = [new(name, 1, 3)] }));
        }
    }

    /// <summary>
    /// With random grouping, adds a single-member group for each pal, alpha, Terraria monster, Terraria boss, human,
    /// police, guard, trader, pal trader, special, tower human, police pal and villager species the form allows.
    /// </summary>
    private void AddRandomAdditions() {
        if (settings.Bool(SettingNames.SpawnPals)) {
            data.PalList.ForEach(name => _basicSpawns.Add(name, new() { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnAlphas)) {
            data.PalList.FindAll(data.BossName.ContainsKey).ConvertAll(name => data.BossName[name])
                .ForEach(name => _bossSpawns.Add(name, new() { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnTerraria)) {
            data.TerrariaMonsters.ForEach(name => _basicSpawns.Add(name, new() { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnTerrariaBosses)) {
            data.TerrariaMonstersBosses.ForEach(name => _bossSpawns.Add(name, new() { SpawnList = [new(name)] }));
        }

        _humanSpawns.AddRange(((IEnumerable<string>)
        [
            .. settings.Bool(SettingNames.SpawnHumans) ? CharacterNames.Humans : [],
            .. settings.Bool(SettingNames.SpawnPolice) ? CharacterNames.Police : [],
            .. settings.Bool(SettingNames.SpawnGuards) ? CharacterNames.Guards : [],
            .. settings.Bool(SettingNames.SpawnTraders) ? CharacterNames.Traders : [],
            .. settings.Bool(SettingNames.SpawnPalTraders) ? CharacterNames.PalTraders : [],
            .. settings.Bool(SettingNames.SpawnSpecial) ? CharacterNames.SpecialHumans : [],
            .. settings.Bool(SettingNames.SpawnTowerHumans) ? data.TowerHumanNames : [],
        ]).Select(name => new SpawnEntry { SpawnList = [new(name)] }));

        if (settings.Bool(SettingNames.SpawnPolicePals)) {
            data.PolicePalNames.ForEach(name => _basicSpawns.Add(name, new() { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnVillagers)) {
            _humanSpawns.AddRange(CharacterNames.Villagers.Select(name => new SpawnEntry { SpawnList = [new(name)] }));
        }
    }

    /// <summary>
    /// Adds a single-member group for each tower boss, tower non-boss, raid boss, predator, human boss and useless
    /// human that the form allows, with either grouping.
    /// </summary>
    private void AddSpecialAdditions() {
        if (settings.Bool(SettingNames.SpawnTowerBosses)) {
            data.TowerBossNames.ForEach(name => _bossSpawns.Add(name, new() { SpawnList = [new(name)] }));
            data.TowerNonBossNames.ForEach(name => _basicSpawns.Add(name, new() { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnRaidBosses)) {
            data.RaidBossNames.ForEach(name => _bossSpawns.Add(name, new() { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnPredators)) {
            data.PredatorNames.ForEach(name => _bossSpawns.Add(name, new() { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnHumanBosses)) {
            data.HumanBossNames.ForEach(name => _bossSpawns.Add(name, new() { SpawnList = [new(name)] }));
        }

        if (settings.Bool(SettingNames.SpawnUselessHumans)) {
            _humanSpawns.AddRange(CharacterNames.UselessHumans
                .Select(name => new SpawnEntry { SpawnList = [new(name)] }));
        }
    }
    /// <summary>
    /// Returns every species name the form's spawn options allow, plus the placeholder name <c>RowName</c>.
    /// </summary>
    private ICollection<string> GetAllowedNames(SettingValues settings) => [
        .. settings.Bool(SettingNames.SpawnPals) ? data.PalList : [],
        .. settings.Bool(SettingNames.SpawnAlphas)
            ? data.PalList.FindAll(data.BossName.ContainsKey).ConvertAll(name => data.BossName[name])
            : [],
        .. settings.Bool(SettingNames.SpawnTowerBosses) ? data.TowerBossNames : [],
        .. settings.Bool(SettingNames.SpawnRaidBosses) ? data.RaidBossNames : [],
        .. settings.Bool(SettingNames.SpawnPredators) ? data.PredatorNames : [],
        .. settings.Bool(SettingNames.SpawnHumanBosses) ? data.HumanBossNames : [],
        .. settings.Bool(SettingNames.SpawnHumans) ? CharacterNames.Humans : [],
        .. settings.Bool(SettingNames.SpawnPolice) ? CharacterNames.Police : [],
        .. settings.Bool(SettingNames.SpawnGuards) ? CharacterNames.Guards : [],
        .. settings.Bool(SettingNames.SpawnTraders) ? CharacterNames.Traders : [],
        .. settings.Bool(SettingNames.SpawnPalTraders) ? CharacterNames.PalTraders : [],
        .. settings.Bool(SettingNames.SpawnSpecial) ? CharacterNames.SpecialHumans : [],
        .. settings.Bool(SettingNames.SpawnTerraria) ? data.TerrariaMonsters : [],
        .. settings.Bool(SettingNames.SpawnTerrariaBosses) ? data.TerrariaMonstersBosses : [],
        .. settings.Bool(SettingNames.SpawnTowerHumans) ? data.TowerHumanNames : [],
        .. settings.Bool(SettingNames.SpawnPolicePals) ? data.PolicePalNames : [],
        .. settings.Bool(SettingNames.SpawnUselessHumans) ? CharacterNames.UselessHumans : [],
        .. settings.Bool(SettingNames.SpawnVillagers) ? CharacterNames.Villagers : [],
        UnrealNames.RowName
    ];

    /// <summary>
    /// Sets the option fields from the values of <c>settings</c>, each limited to its allowed range. A field whose
    /// range depends on another field is set after that field.
    /// </summary>
    private void ReadOptions() {
        _minGroup = Math.Max(1, settings.Int(SettingNames.GroupMin));
        _maxGroup = Math.Max(_minGroup, settings.Int(SettingNames.GroupMax));
        _minGroupBoss = Math.Max(1, settings.Int(SettingNames.GroupMinBoss));
        _maxGroupBoss = Math.Max(_minGroupBoss, settings.Int(SettingNames.GroupMaxBoss));
        _spawnListSize = Math.Max(1, settings.Int(SettingNames.SpawnListSize));
        _vanillaPlusChance = Math.Clamp(settings.Int(SettingNames.VanillaPlusChance), 1, 99) / 100.0;
        _fieldLevel = Math.Max(0, settings.Int(SettingNames.FieldLevel)) / 100.0f;
        _dungeonLevel = Math.Max(0, settings.Int(SettingNames.DungeonLevel)) / 100.0f;
        _fieldBossLevel = Math.Max(0, settings.Int(SettingNames.FieldBossLevel)) / 100.0f;
        _dungeonBossLevel = Math.Max(0, settings.Int(SettingNames.DungeonBossLevel)) / 100.0f;
        _predatorLevel = Math.Max(0, settings.Int(SettingNames.PredatorLevel)) / 100.0f;
        _cageLevel = Math.Max(0, settings.Int(SettingNames.CageLevel)) / 100.0f;
        _levelCap = settings.Bool(SettingNames.EnableLevelCap) ? Math.Max(1, settings.Int(SettingNames.LevelCap)) : 80;
        _randomLevelMin = Math.Clamp(settings.Int(SettingNames.RandomLevelMin), 1, _levelCap);
        _randomLevelMax = Math.Clamp(settings.Int(SettingNames.RandomLevelMax), _randomLevelMin, _levelCap);
        _rarity67MinLevel = Math.Clamp(settings.Int(SettingNames.Rarity67MinLevel), 1, _levelCap);
        _rarity8UpMinLevel = Math.Clamp(settings.Int(SettingNames.Rarity8UpMinLevel), 1, _levelCap);
        _bossesEverywhereChance = Math.Clamp(settings.Int(SettingNames.BossesEverywhereChance), 1, 100) / 100.0;
        _bossesEverywhereDungeonsChance = Math.Clamp(settings.Int(SettingNames.BossesEverywhereDungeonsChance), 1,
            100) / 100.0;
        _bossEggsChance = Math.Clamp(settings.Int(SettingNames.BossEggsChance), 1, 100) / 100.0;
        _weightUniformMin = Math.Max(1, settings.Int(SettingNames.WeightUniformMin));
        _weightUniformMax = Math.Max(_weightUniformMin, settings.Int(SettingNames.WeightUniformMax));
        _humanRarity = Math.Clamp(settings.Int(SettingNames.HumanRarity), 1, 20);
        _humanBossRarity = Math.Clamp(settings.Int(SettingNames.HumanBossRarity), 1, 20);
        _maxCageRarity = Math.Clamp(settings.Int(SettingNames.MaxCageRarity), 1, 20);
        _humanWeight = Math.Max(0, settings.Int(SettingNames.HumanWeight)) / 100.0f;
        _humanWeightAggro = Math.Max(0, settings.Int(SettingNames.HumanWeightAggro)) / 100.0f;
        _weightNightOnly = Math.Max(0, Convert.ToDouble(settings.Decimal(SettingNames.WeightNightOnly)));
        _baseCountMin = Math.Max(0, settings.Int(SettingNames.BaseCountMin));
        _baseCountMax = Math.Max(Math.Max(1, _baseCountMin), settings.Int(SettingNames.BaseCountMax));
        _fieldCount = Math.Max(0, settings.Int(SettingNames.FieldCount)) / 100.0f;
        _dungeonCount = Math.Max(0, settings.Int(SettingNames.DungeonCount)) / 100.0f;
        _fieldBossCount = Math.Max(0, settings.Int(SettingNames.FieldBossCount)) / 100.0f;
        _dungeonBossCount = Math.Max(0, settings.Int(SettingNames.DungeonBossCount)) / 100.0f;
        _predatorCount = Math.Max(0, settings.Int(SettingNames.PredatorCount)) / 100.0f;
        _countClampMin = Math.Max(0, settings.Int(SettingNames.CountClampMin));
        _countClampMax = Math.Max(Math.Max(1, _countClampMin), settings.Int(SettingNames.CountClampMax));
        _countClampFirstMin = Math.Max(0, settings.Int(SettingNames.CountClampFirstMin));
        _countClampFirstMax = Math.Max(Math.Max(1, _countClampFirstMin), settings.Int(SettingNames.CountClampFirstMax));
        _countClampBossMin = Math.Max(0, settings.Int(SettingNames.CountClampBossMin));
        _countClampBossMax = Math.Max(Math.Max(1, _countClampBossMin), settings.Int(SettingNames.CountClampBossMax));
        _countClampFirstBossMin = Math.Max(0, settings.Int(SettingNames.CountClampFirstBossMin));
        _countClampFirstBossMax =
            Math.Max(Math.Max(1, _countClampFirstBossMin), settings.Int(SettingNames.CountClampFirstBossMax));
        _eggRespawnTime = settings.EggRespawnTime();
    }

    /// <summary>
    /// Randomizes the spawn areas the form selects using the lists from <see cref="GenerateSpawnLists"/> and the
    /// form's seed, and applies the level, count and weight options. Marks changed areas as modified and returns the
    /// sorted area list. Also writes the output log when <c>outputLog</c> is set and, if
    /// <c>autoSaveGenerationData</c> is set, the generation data.
    /// </summary>
    /// <returns>A copy of all areas with the selected ones randomized, sorted with
    /// <see cref="AreaData.AreaSortFunc"/>.</returns>
    private List<AreaData> RandomizeAndSaveAssets() {
        _outputLogBuilder = outputLog ? new($"Random Seed: {settings.Int(SettingNames.RandomSeed)}\n\n") : null!;
        ReadOptions();
        _totalSpeciesCount = 0;

        PreparePools();

        _random = new(settings.Int(SettingNames.RandomSeed));
        SelectAreas();

        SortAreas();

        (_palsAdded, _pals8UpAdded) = (0, 0);
        (_bossesAdded, _bosses8UpAdded) = (0, 0);

        foreach (AreaData area in _subList) {
            GenerateArea(area);
        }

        if (_equalizeAreaRarity) {
            EqualizeAreas();
            FinishEqualizedAreas();
        }

        if (!settings.Bool(SettingNames.MethodNone)) {
            foreach (AreaData area in _subList.FindAll(area => !area.IsBoss && !area.IsCage
                && BossesEverywhere(area))) {
                MergeBossesEverywhere(area);
            }

            if (settings.Bool(SettingNames.RandomizeHumanBosses)) {
                RandomizeHumanBossNames();
            }

            if (settings.Bool(SettingNames.RandomizeHumanBossesPals)) {
                RandomizeHumanBossPals();
            }

            if (settings.Bool(SettingNames.RandomizeHumanBosses)
                || settings.Bool(SettingNames.RandomizeHumanBossesPals)) {
                ApplyHumanBossLevels();
            }
        }

        _areaList.Sort(AreaData.AreaSortFunc);

        if (outputLog) {
            WriteOutputLog();
        }

        SaveGenerationData();

        return _areaList;
    }

    /// <summary>
    /// Prepares the pools before the first area. <see cref="_swapMap"/> starts empty, the original basic pool holds
    /// the basic and human spawn groups, and the original boss pool the boss spawn groups. Unless the form's method is
    /// no randomization, it applies <see cref="ApplyCustomWeightFilter"/>, then, when
    /// <c>Rarity9UpBossOnly</c> is on, removes with <see cref="FilterSpawns"/> each species that is no
    /// boss and passes <see cref="Rarity8Up"/> with 9, and then applies <see cref="ForceAddLevels"/>. The current
    /// pools and the backups become copies of the original pools. <see cref="_allowedNames"/> gets the names of
    /// <see cref="GetAllowedNames"/>, plus each species name with a quest prefix whose rest is allowed, and each
    /// species name ending in <c>_Invader</c> whose rest without its quest prefix and that ending is allowed.
    /// </summary>
    private void PreparePools() {
        _swapMap = [];
        _basicSpawnsOriginal = [.. _basicSpawns.Values, .. _humanSpawns];
        _bossSpawnsOriginal = [.. _bossSpawns.Values];

        if (!settings.Bool(SettingNames.MethodNone)) {
            ApplyCustomWeightFilter();

            if (settings.Bool(SettingNames.Rarity9UpBossOnly)) {
                FilterSpawns(_basicSpawnsOriginal, _bossSpawnsOriginal,
                    spawnEntry => spawnEntry.SpawnList.RemoveAll(x => !data.IsBoss(x) && Rarity8Up(x, 9)));
            }

            ForceAddLevels();
        }

        _basicSpawnsCurrent = [.. _basicSpawnsOriginal];
        _bossSpawnsCurrent = [.. _bossSpawnsOriginal];
        _basicSpawnsOriginalBackup = [.. _basicSpawnsOriginal];
        _bossSpawnsOriginalBackup = [.. _bossSpawnsOriginal];
        _allowedNames = [.. GetAllowedNames(settings)];

        foreach (string name in data.PalData.Keys) {
            Match questNameMatch = NamePatterns.QuestNameRegex().Match(name);

            if (questNameMatch.Groups["prefix"].Value.Length != 0
                    && _allowedNames.Contains(questNameMatch.Groups["name"].Value)
                || name.EndsWith(NameAffixes.InvaderSuffix, StringComparison.OrdinalIgnoreCase)
                    && _allowedNames.Contains(questNameMatch.Groups["name"].Value[..^NameAffixes.InvaderSuffix.Length])
                ) {
                _allowedNames.Add(name);
            }
        }
    }

    /// <summary>
    /// When <c>WeightTypeCustom</c> is on, removes with <see cref="FilterSpawns"/> each pal whose
    /// <see cref="Rarity"/>, clamped to 1 to 20, is not between 11 and 19 and has the weight 0 in
    /// <c>WeightCustom</c>. Then replaces those weights with a copy in which each is at least 1.
    /// </summary>
    private void ApplyCustomWeightFilter() {
        if (settings.Bool(SettingNames.WeightTypeCustom)) {
            FilterSpawns(_basicSpawnsOriginal, _bossSpawnsOriginal,
                spawnEntry => spawnEntry.SpawnList.RemoveAll(spawnData => {
                    if (!data.PalData[spawnData.Name].IsPal) {
                        return false;
                    }

                    int rarity = Math.Clamp(Rarity(spawnData), 1, 20);
                    return !(rarity > 10 && rarity < 20) && settings.IntList(SettingNames.WeightCustom)[rarity] == 0;
                }));
            settings.Set(SettingNames.WeightCustom,
                settings.IntList(SettingNames.WeightCustom).Select(x => Math.Max(1, x)).ToArray());
        }
    }

    /// <summary>
    /// Replaces both original pools with clones of their groups and applies <paramref name="filterAction"/> to each
    /// group, those of the basic pool first. Then removes from the basic pool the groups left without species, and
    /// from the boss pool also the groups whose first species is no boss. A pool that this removal empties is set to
    /// <paramref name="basicOrig"/> or <paramref name="bossOrig"/>.
    /// </summary>
    private void FilterSpawns(List<SpawnEntry> basicOrig, List<SpawnEntry> bossOrig, Action<SpawnEntry> filterAction) {
        _basicSpawnsOriginal = _basicSpawnsOriginal.ConvertAll(x => x.Clone());
        _bossSpawnsOriginal = _bossSpawnsOriginal.ConvertAll(x => x.Clone());

        foreach (SpawnEntry spawnEntry in (IEnumerable<SpawnEntry>)[.. _basicSpawnsOriginal,
            .. _bossSpawnsOriginal]) {
            filterAction(spawnEntry);
        }

        if (_basicSpawnsOriginal.RemoveAll(x => x.SpawnList.Count == 0) != 0
            && _basicSpawnsOriginal.Count == 0) {
            _basicSpawnsOriginal = basicOrig;
        }

        if (_bossSpawnsOriginal.RemoveAll(x => x.SpawnList.Count == 0 || !data.IsBoss(x.SpawnList[0])) != 0
            && _bossSpawnsOriginal.Count == 0) {
            _bossSpawnsOriginal = bossOrig;
        }
    }

    /// <summary>
    /// When <c>ForceAddLevel</c> and <c>GroupVanilla</c> are both on, sets the levels
    /// of each group of the original boss pool with <see cref="ForceEntryLevels"/>.
    /// </summary>
    private void ForceAddLevels() {
        if (settings.Bool(SettingNames.ForceAddLevel) && settings.Bool(SettingNames.GroupVanilla)) {
            foreach (SpawnEntry spawnEntry in _bossSpawnsOriginal) {
                ForceEntryLevels(spawnEntry);
            }
        }
    }

    /// <summary>
    /// When <paramref name="spawnEntry"/> holds a species that is no boss, sets the levels of each boss in it to
    /// <see cref="_minBossLevel"/> and <see cref="_maxBossLevel"/>, and of each other species to
    /// <see cref="_minAddLevel"/> and <see cref="_maxAddLevel"/>.
    /// </summary>
    private void ForceEntryLevels(SpawnEntry spawnEntry) {
        if (spawnEntry.SpawnList.Exists(x => !data.IsBoss(x))) {
            foreach (SpawnData spawnData in spawnEntry.SpawnList) {
                if (data.IsBoss(spawnData)) {
                    spawnData.MinLevel = _minBossLevel;
                    spawnData.MaxLevel = _maxBossLevel;
                } else {
                    spawnData.MinLevel = _minAddLevel;
                    spawnData.MaxLevel = _maxAddLevel;
                }
            }
        }
    }

    /// <summary>
    /// Sets <see cref="_areaList"/> to a copy of all areas and <see cref="_subList"/> to those of them whose kind
    /// the form selects for randomization. An all-area area is selected by the form's all-area option alone, and
    /// another single spawn area by its single spawn option alone. Human boss areas are never selected, and the sheep
    /// ball spawner is not when the form's start sheep ball option is on. Unless the form's method is no
    /// randomization, <see cref="_subList"/> then gets a clone of each selected area that is no boss and no cage and
    /// passes <see cref="BossesEverywhere"/>, marked as a boss area and with a <c>~</c> in front of its file name.
    /// </summary>
    private void SelectAreas() {
        _areaList = data.AreaDataCopy();
        _subList = _areaList.FindAll(area =>
            (
                (settings.Bool(SettingNames.RandomizeField) || !area.IsField)
                && (settings.Bool(SettingNames.RandomizeDungeons) || !area.IsDungeon)
                && (settings.Bool(SettingNames.RandomizeDungeonBosses) || !area.IsDungeonBoss)
                && (settings.Bool(SettingNames.RandomizeFieldBosses) || !area.IsFieldBoss)
                && (settings.Bool(SettingNames.RandomizeCages) || !area.IsCage)
                && (settings.Bool(SettingNames.RandomizeEggs) || !area.IsEgg)
                && (settings.Bool(SettingNames.RandomizeAllArea) || !area.IsAllArea)
                && (settings.Bool(SettingNames.RandomizeSingleSpawns) || !area.IsSingleSpawn)
                // Make global spawn setting take priority
                || (settings.Bool(SettingNames.RandomizeAllArea) || !area.IsAllArea)
                &&
                    (settings.Bool(SettingNames.RandomizeAllArea) && area.IsAllArea
                    || settings.Bool(SettingNames.RandomizeSingleSpawns) && area.IsSingleSpawn)
            )
            && (!settings.Bool(SettingNames.StartSheepBall)
                || area.Filename != AssetPaths.SheepBallSpawner)
            && !area.IsHumanBoss);

        if (!settings.Bool(SettingNames.MethodNone)) {
            List<AreaData> addedBosses = _subList.FindAll(area => !area.IsBoss && !area.IsCage
                && BossesEverywhere(area)).ConvertAll(x => x.Clone());

            foreach (AreaData area in addedBosses) {
                area.IsBoss = true;
                area.Filename = $"~{area.Filename}";
            }

            _subList.AddRange(addedBosses);
        }
    }

    /// <summary>
    /// Sorts <see cref="_subList"/> into the order the areas are randomized: areas that are no egg first, then those
    /// that are no cage, then those without a <c>~</c> in front of the file name, then those that are no boss area,
    /// then those outside dungeons, then all-area areas, then those that are not <see cref="NightOnly"/>, and the rest
    /// by file name. Then sets <see cref="_equalizeAreaRarity"/> to the form's option to equalize area rarity, unless
    /// the form's method is no randomization, all species or global swap, or its vanilla restriction is on.
    /// </summary>
    private void SortAreas() {
        _subList.Sort((x, y) => {
            if (x.IsEgg != y.IsEgg) {
                return (x.IsEgg ? 1 : 0) - (y.IsEgg ? 1 : 0);
            }

            if (x.IsCage != y.IsCage) {
                return (x.IsCage ? 1 : 0) - (y.IsCage ? 1 : 0);
            }

            bool bossesEverywhereX = x.Filename.StartsWith('~');
            bool bossesEverywhereY = y.Filename.StartsWith('~');

            if (bossesEverywhereX != bossesEverywhereY) {
                return (bossesEverywhereX ? 1 : 0) - (bossesEverywhereY ? 1 : 0);
            }

            if (x.IsBoss != y.IsBoss) {
                return (x.IsBoss ? 1 : 0) - (y.IsBoss ? 1 : 0);
            }

            if (x.IsInDungeon != y.IsInDungeon) {
                return (x.IsInDungeon ? 1 : 0) - (y.IsInDungeon ? 1 : 0);
            }

            if (x.IsAllArea != y.IsAllArea) {
                return (y.IsAllArea ? 1 : 0) - (x.IsAllArea ? 1 : 0);
            }

            bool nightOnlyX = NightOnly(x);
            bool nightOnlyY = NightOnly(y);

            if (nightOnlyX != nightOnlyY) {
                return (nightOnlyX ? 1 : 0) - (nightOnlyY ? 1 : 0);
            }

            return string.Compare(x.Filename, y.Filename);
        });
        _equalizeAreaRarity = settings.Bool(SettingNames.EqualizeAreaRarity) && !settings.Bool(SettingNames.MethodNone)
            && !settings.Bool(SettingNames.MethodFull) && !settings.Bool(SettingNames.MethodGlobalSwap)
            && !settings.Bool(SettingNames.VanillaRestrict);
    }

    /// <summary>
    /// Returns true when the form's rarity 8 or more check is on, its rarity 8 or more solo option is off,
    /// <paramref name="groupSize"/> is not 1, and the count of species added so far that pass <see cref="Rarity8Up"/>,
    /// plus one, times the count of <paramref name="original"/> is at most the count of other species added so far,
    /// plus the group size, times the count of entries of <paramref name="original"/> whose first species passes
    /// <see cref="Rarity8Up"/>. Uses the boss counters when <paramref name="isBoss"/> is set.
    /// </summary>
    private bool ShouldAdd8UpPal(List<SpawnEntry> original, int groupSize, bool isBoss) {
        if (settings.Bool(SettingNames.Rarity8UpSolo) || !settings.Bool(SettingNames.Rarity8UpSanity)
            || groupSize == 1) {
            return false;
        }

        int pals8UpCount = original.Count(x => Rarity8Up(x.SpawnList[0]));

        return isBoss
            ? (_bosses8UpAdded + 1) * original.Count <= (_bossesAdded + groupSize) * pals8UpCount
            : (_pals8UpAdded + 1) * original.Count <= (_palsAdded + groupSize) * pals8UpCount;
    }

    /// <summary>
    /// Returns whether the form's night-only option for the kind of <paramref name="area"/> (field, dungeon,
    /// dungeon boss or field boss) equals <paramref name="condition"/>.
    /// </summary>
    private bool NightOnly(AreaData area, bool condition = true) =>
            (settings.Bool(SettingNames.NightOnly) == condition && area.IsField)
            || (settings.Bool(SettingNames.NightOnlyDungeons) == condition && area.IsDungeon)
            || (settings.Bool(SettingNames.NightOnlyDungeonBosses) == condition && area.IsDungeonBoss)
            || (settings.Bool(SettingNames.NightOnlyBosses) == condition && area.IsFieldBoss);

    /// <summary>
    /// Returns whether the form puts bosses in <paramref name="area"/>: its boss egg option for an egg, its dungeon
    /// option for an area in a dungeon, else its field option. With the vanilla restriction on, only for an egg, a
    /// cage or an area that does not hold only humans.
    /// </summary>
    private bool BossesEverywhere(AreaData area) => (area.IsEgg ? settings.Bool(SettingNames.BossEggs)
        : (area.IsInDungeon ? settings.Bool(SettingNames.BossesEverywhereDungeons)
            : settings.Bool(SettingNames.BossesEverywhere)))
        && (!settings.Bool(SettingNames.VanillaRestrict) || area.IsEgg || area.IsCage || !area.IsOnlyHumans);

    /// <summary>
    /// Returns the form's chance of bosses everywhere for an egg, an area in a dungeon or another area.
    /// </summary>
    private double BossesEverywhereChance(AreaData area) => area.IsEgg
        ? _bossEggsChance
        : (area.IsInDungeon ? _bossesEverywhereDungeonsChance : _bossesEverywhereChance);

    /// <summary>
    /// Returns the rarity of <paramref name="spawnData"/>: the form's human or human boss rarity for a human. For a
    /// boss whose name does not start with <c>BOSS_</c>, the higher of its own rarity and that of the name after the
    /// first <c>_</c>. For a name with <c>BOSS_</c>, the rarity of the name without it if that is known, else its own.
    /// Any other species has its own rarity.
    /// </summary>
    private int Rarity(SpawnData spawnData) {
        if (!data.PalData[spawnData.Name].IsPal) {
            return data.IsBoss(spawnData) ? _humanBossRarity : _humanRarity;
        }

        if (!data.IsBoss(spawnData)
            || !spawnData.Name.StartsWith(NameAffixes.BossPrefix, StringComparison.OrdinalIgnoreCase)) {
            int rarity = data.PalData[spawnData.Name].Rarity;

            if (data.IsBoss(spawnData)) {
                int baseRarity = data.PalData[spawnData.Name[(spawnData.Name.IndexOf('_') + 1)..]].Rarity;
                return Math.Max(baseRarity, rarity);
            }

            return rarity;
        }

        return data.PalData.TryGetValue(spawnData.Name[NameAffixes.BossPrefix.Length..], out var baseData)
            ? baseData.Rarity
            : data.PalData[spawnData.Name].Rarity;
    }

    /// <summary>
    /// Returns <see cref="Rarity"/> of <paramref name="spawnData"/>, except for a human when
    /// <paramref name="customHumanRarity"/> is not set: then the rarity from the game data.
    /// </summary>
    private int RarityEx(SpawnData spawnData, bool customHumanRarity = true) =>
        !data.PalData[spawnData.Name].IsPal && !customHumanRarity
            ? data.PalData[spawnData.Name].Rarity
            : Rarity(spawnData);

    /// <summary>
    /// Returns whether <see cref="Rarity"/> of <paramref name="spawnData"/> is at least <paramref name="min"/>.
    /// A name that ends in <c>PlantSlime_Flower</c> never is.
    /// </summary>
    private bool Rarity8Up(SpawnData spawnData, int min = 8) => Rarity(spawnData) >= min
        && !spawnData.Name.EndsWith(CharacterNames.FlowerPlantSlime, StringComparison.OrdinalIgnoreCase);

    /// <summary>
    /// Returns the form's level multiplier for <paramref name="spawnData"/>: 1 in an egg, the cage level in a cage,
    /// the predator level for a <c>PREDATOR_</c> name, else the dungeon or field level of a boss or of another
    /// species.
    /// </summary>
    private float LevelMultiplierEx(SpawnData spawnData, bool isDungeon, bool isCage, bool isEgg) {
        if (isEgg) {
            return 1;
        }

        if (isCage) {
            return _cageLevel;
        }

        if (spawnData.Name.StartsWith(NameAffixes.PredatorPrefix, StringComparison.OrdinalIgnoreCase)) {
            return _predatorLevel;
        }

        if (isDungeon) {
            return data.IsBoss(spawnData) ? _dungeonBossLevel : _dungeonLevel;
        }

        return data.IsBoss(spawnData) ? _fieldBossLevel : _fieldLevel;
    }

    /// <summary>
    /// Returns the form's count multiplier for <paramref name="spawnData"/>: 1 in a cage, the predator count for a
    /// <c>PREDATOR_</c> name, else the dungeon or field count of a boss or of another species.
    /// </summary>
    private float CountMultiplierEx(SpawnData spawnData, bool isDungeon, bool isCage) {
        if (isCage) {
            return 1;
        }

        if (spawnData.Name.StartsWith(NameAffixes.PredatorPrefix, StringComparison.OrdinalIgnoreCase)) {
            return _predatorCount;
        }

        if (isDungeon) {
            return data.IsBoss(spawnData) ? _dungeonBossCount : _dungeonCount;
        }

        return data.IsBoss(spawnData) ? _fieldBossCount : _fieldCount;
    }

    /// <summary>
    /// Sets the levels of each species of <paramref name="spawnEntry"/> from the level range of
    /// <paramref name="area"/>, its night range when the entry is night-only and the area has one. The first species
    /// gets that range. Each other species gets it scaled by the ratio of its own range and average to those of the
    /// first, or keeps its own range when the first has none. <paramref name="levelMultiplier"/> gives each
    /// species' multiplier, and the rarity boost applies outside cages and eggs.
    /// </summary>
    private void GenerateLevels(SpawnEntry spawnEntry, AreaData area, Func<SpawnData, float> levelMultiplier) {
        int minLevel, maxLevel;

        if (spawnEntry.NightOnly && area.MinLevelNight != 0) {
            minLevel = area.MinLevelNight;
            maxLevel = area.MaxLevelNight;
        } else {
            minLevel = area.MinLevel;
            maxLevel = area.MaxLevel;
        }

        float range = maxLevel - minLevel;
        float average = (maxLevel + minLevel) / 2.0f;

        if (spawnEntry.SpawnList.Count > 1) {
            float firstRange = spawnEntry.SpawnList[0].MaxLevel - spawnEntry.SpawnList[0].MinLevel;
            float firstAverage = (spawnEntry.SpawnList[0].MaxLevel + spawnEntry.SpawnList[0].MinLevel) / 2.0f;

            for (int i = 1; i < spawnEntry.SpawnList.Count; ++i) {
                float currentRange = spawnEntry.SpawnList[i].MaxLevel - spawnEntry.SpawnList[i].MinLevel;
                float currentAverage = (spawnEntry.SpawnList[i].MaxLevel + spawnEntry.SpawnList[i].MinLevel) / 2.0f;
                float newRange = (firstRange == 0 ? currentRange : range * currentRange / firstRange);
                ApplyLevelRange(spawnEntry.SpawnList[i], levelMultiplier(spawnEntry.SpawnList[i]),
                    average * currentAverage / firstAverage, newRange, !area.IsCage && !area.IsEgg);
            }
        }

        ApplyLevelRange(spawnEntry.SpawnList[0], levelMultiplier(spawnEntry.SpawnList[0]), average, range,
            !area.IsCage && !area.IsEgg);
    }

    /// <summary>
    /// Sets the levels of <paramref name="spawnData"/> from <paramref name="average"/>,
    /// <paramref name="range"/> and <paramref name="multiplier"/> with the form's level scale mode, or to the form's
    /// random level range in the random mode. With <paramref name="rarityCheck"/> and the form's rarity level boost
    /// set, a pal of rarity 6 or 7 (not <c>NightFox</c>) gets at least the rarity 6 and 7 minimum level, and one of
    /// rarity 8 or more (not <c>PlantSlime_Flower</c>) the rarity 8 and up minimum level.
    /// </summary>
    private void ApplyLevelRange(SpawnData spawnData, float multiplier, float average, float range,
        bool rarityCheck = true) {
        int forcedMinimum = 1;

        if (settings.Bool(SettingNames.RarityLevelBoost) && rarityCheck && data.IsPal(spawnData)) {
            int rarity = Rarity(spawnData);

            if ((rarity == 6 || rarity == 7)
                && !spawnData.Name.EndsWith(CharacterNames.NightFox, StringComparison.OrdinalIgnoreCase)) {
                forcedMinimum = _rarity67MinLevel;
            } else if (rarity >= 8
                && !spawnData.Name.EndsWith(CharacterNames.FlowerPlantSlime, StringComparison.OrdinalIgnoreCase)) {
                forcedMinimum = _rarity8UpMinLevel;
            }
        }

        if (settings.Choice(SettingNames.LevelScaleMode) == "Random") {
            spawnData.MinLevel = Math.Max(_randomLevelMin, forcedMinimum);
            spawnData.MaxLevel = Math.Clamp(_randomLevelMax, spawnData.MinLevel, _levelCap);
        } else {
            ScaleLevelRange(spawnData, multiplier, average, range, forcedMinimum);
        }
    }

    /// <summary>
    /// Sets the levels of <paramref name="spawnData"/> for every level scale mode but the random one. The range
    /// <paramref name="range"/> around <paramref name="average"/>, within 1 and the level cap, gets
    /// <paramref name="multiplier"/> on its maximum, its minimum or both, or is moved to a new average. The minimum
    /// level is at least <paramref name="forcedMinimum"/>.
    /// </summary>
    private void ScaleLevelRange(SpawnData spawnData, float multiplier, float average, float range, int forcedMinimum) {
        int minLevel = Math.Clamp(Convert.ToInt32(average - range / 2.0f), 1, _levelCap);
        int maxLevel = Math.Clamp(Convert.ToInt32(average + range / 2.0f), minLevel, _levelCap);

        if (settings.Choice(SettingNames.LevelScaleMode) == "Max. Level") {
            spawnData.MinLevel = Math.Max(minLevel, forcedMinimum);
            spawnData.MaxLevel =
                Math.Clamp(Convert.ToInt32(maxLevel * multiplier), spawnData.MinLevel, _levelCap);
        } else if (settings.Choice(SettingNames.LevelScaleMode) == "Min. Level") {
            spawnData.MaxLevel = Math.Max(maxLevel, forcedMinimum);
            spawnData.MinLevel =
                Math.Clamp(Convert.ToInt32(minLevel * multiplier), forcedMinimum, spawnData.MaxLevel);
        } else if (settings.Choice(SettingNames.LevelScaleMode) == "Full") {
            spawnData.MinLevel = Math.Clamp(Convert.ToInt32(minLevel * multiplier), forcedMinimum, _levelCap);
            spawnData.MaxLevel =
                Math.Clamp(Convert.ToInt32(maxLevel * multiplier), spawnData.MinLevel, _levelCap);
        } else {
            ScaleLevelsToAverage(spawnData, multiplier, average, range, forcedMinimum, minLevel, maxLevel);
        }
    }

    /// <summary>
    /// Sets the levels of <paramref name="spawnData"/> around <paramref name="average"/> times
    /// <paramref name="multiplier"/> for the level scale modes Average, LockExtreme and MaxRange. When a level is 1
    /// or the level cap and the average of the two levels is more than 0.49 away from the new average, moves the
    /// other level so that the two average the new average. A <paramref name="forcedMinimum"/> other than 1 raises
    /// the minimum level to it.
    /// </summary>
    private void ScaleLevelsToAverage(SpawnData spawnData, float multiplier, float average, float range,
        int forcedMinimum, int minLevel, int maxLevel) {
        float newAverage = Math.Clamp(average * multiplier, 1, _levelCap);

        if (settings.Choice(SettingNames.LevelScaleMode) == "Average Level") {
            spawnData.MinLevel = Math.Clamp(Convert.ToInt32(newAverage - range / 2.0f), 1, _levelCap);
            spawnData.MaxLevel =
                Math.Clamp(Convert.ToInt32(newAverage + range / 2.0f), spawnData.MinLevel, _levelCap);
        } else if (settings.Choice(SettingNames.LevelScaleMode) == "Extend Min./Max.") {
            if (newAverage > average) {
                spawnData.MinLevel = minLevel;
                ExtendToAverageMax(newAverage, spawnData);
            } else {
                spawnData.MaxLevel = maxLevel;
                ExtendToAverageMin(newAverage, spawnData);
            }
        } else if (settings.Choice(SettingNames.LevelScaleMode) == "Maximize Range") {
            if (newAverage < (_levelCap + 1) / 2.0f) {
                spawnData.MinLevel = 1;
                ExtendToAverageMax(newAverage, spawnData);
            } else {
                spawnData.MaxLevel = _levelCap;
                ExtendToAverageMin(newAverage, spawnData);
            }
        }

        if ((spawnData.MinLevel == 1 || spawnData.MaxLevel == _levelCap)
            && Math.Abs((spawnData.MinLevel + spawnData.MaxLevel) / 2.0f - newAverage) > 0.49f) {
            if (spawnData.MinLevel == 1) {
                ExtendToAverageMax(newAverage, spawnData);
            } else if (spawnData.MaxLevel == _levelCap) {
                ExtendToAverageMin(newAverage, spawnData);
            }
        }

        if (forcedMinimum != 1) {
            spawnData.MinLevel = Math.Max(spawnData.MinLevel, forcedMinimum);
            spawnData.MaxLevel = Math.Clamp(spawnData.MaxLevel, spawnData.MinLevel, _levelCap);
        }
    }

    /// <summary>
    /// Sets the minimum level of <paramref name="spawnData"/> so that its two levels average
    /// <paramref name="avg"/>, within 1 and its maximum level.
    /// </summary>
    private void ExtendToAverageMin(float avg, SpawnData spawnData) => spawnData.MinLevel =
        Math.Clamp(Convert.ToInt32(2 * avg - spawnData.MaxLevel), 1, spawnData.MaxLevel);

    /// <summary>
    /// Sets the maximum level of <paramref name="spawnData"/> so that its two levels average
    /// <paramref name="avg"/>, within its minimum level and the level cap.
    /// </summary>
    private void ExtendToAverageMax(float avg, SpawnData spawnData) => spawnData.MaxLevel =
        Math.Clamp(Convert.ToInt32(2 * avg - spawnData.MinLevel), spawnData.MinLevel, _levelCap);

    /// <summary>
    /// Generates the entries of <paramref name="area"/>. Outside the form's no randomization method it randomizes the
    /// area with <see cref="RandomizeArea"/>, passing <see cref="NightOnly"/> of the area.
    /// Under that method it fits the entries of the area with <see cref="FilterVanillaSpawns"/> and writes the area
    /// with <see cref="WriteAreaAsset"/>, which marks it as modified when the fit changed anything.
    /// </summary>
    private void GenerateArea(AreaData area) {
        bool nightOnly = NightOnly(area);

        // NOT No Randomization
        if (!settings.Bool(SettingNames.MethodNone)) {
            RandomizeArea(area, nightOnly);
        }
        // No Randomization
        else {
            WriteAreaAsset(area, FilterVanillaSpawns(area.SpawnEntries, area));
        }
    }

    /// <summary>
    /// Returns <see cref="LevelMultiplierEx"/> of <paramref name="spawnData"/> for the kind of
    /// <paramref name="area"/>.
    /// </summary>
    private float LevelMultiplier(SpawnData spawnData, AreaData area)
        => LevelMultiplierEx(spawnData, area.IsInDungeon, area.IsCage, area.IsEgg);

    /// <summary>
    /// Returns <see cref="CountMultiplierEx"/> of <paramref name="spawnData"/> for the kind of
    /// <paramref name="area"/>, an egg counted as a cage.
    /// </summary>
    private float CountMultiplier(SpawnData spawnData, AreaData area)
        => CountMultiplierEx(spawnData, area.IsInDungeon, area.IsCage || area.IsEgg);

    /// <summary>
    /// Returns the form's custom weight for <paramref name="rarity"/> times <paramref name="scale"/>. With
    /// <paramref name="lerp"/>, blends the weights of the two whole rarities around it below 10, and the weights of
    /// 10 and 20 from 10 on. Without it, takes the weight of the rounded rarity below 10, and of 10 or 20 from 10 on.
    /// </summary>
    private float CustomWeight(float rarity, bool lerp, float scale) {
        if (lerp) {
            if (rarity < 10) {
                return float.Lerp(settings.IntList(SettingNames.WeightCustom)[(int)rarity],
                    settings.IntList(SettingNames.WeightCustom)[(int)rarity + 1],
                    Math.Max(0, rarity - float.Truncate(rarity))) * scale;
            } else {
                return float.Lerp(settings.IntList(SettingNames.WeightCustom)[10],
                    settings.IntList(SettingNames.WeightCustom)[20],
                    (Math.Min(rarity, 20) - 10) / 10) * scale;
            }
        } else {
            if (rarity < 10) {
                return settings.IntList(SettingNames.WeightCustom)[Convert.ToInt32(rarity)] * scale;
            } else {
                return settings.IntList(SettingNames.WeightCustom)[
                    Convert.ToInt32((Math.Min(rarity, 20) - 10) / 10) * 10 + 10]
                    * scale;
            }
        }
    }

    /// <summary>
    /// Returns 1 for a pal, else the form's human weight, or its weight for aggressive humans when the species' AI
    /// response is <c>Kill_All</c>.
    /// </summary>
    private float WeightScale(SpawnData spawnData) => data.IsPal(spawnData)
        ? 1
        : (data.PalData[spawnData.Name].AIResponse == CharacterNames.KillAllResponse
            ? _humanWeightAggro
            : _humanWeight);

    /// <summary>
    /// Randomizes the entries of <paramref name="area"/>. The area gets a new empty entry list and, in an egg, the
    /// form's egg respawn time. An area that gets bosses everywhere at a chance of 1 and is no boss area and no cage
    /// ends there, unless it is the first egg. Otherwise it takes the <see cref="VanillaNames"/> of the old entries
    /// and resets the pools with <see cref="ResetPools"/>, and the first egg ends there when it meets the same test.
    /// The new list is filled with <see cref="AddAllSpecies"/> under the all species method, else with
    /// <see cref="AddReplacedEntries"/>, and the area is finished with <see cref="PostProcessArea"/> unless the run
    /// equalizes the rarity of areas.
    /// </summary>
    private void RandomizeArea(AreaData area, bool nightOnly) {
        List<SpawnEntry> spawnEntries = [];
        List<SpawnEntry> spawnEntriesOriginal = area.SpawnEntries;
        area.SpawnEntries = spawnEntries;

        if (area.IsEgg) {
            area.EggRespawnTime = _eggRespawnTime;
        }

        if (BossesEverywhere(area) && !area.IsBoss && BossesEverywhereChance(area) == 1 && !area.IsCage
            && (!area.IsEgg || area.Filename != data.FirstEgg)) {
            return;
        }

        HashSet<string> vanillaNames = VanillaNames(area, spawnEntriesOriginal);

        long weightSum = 0;

        ResetPools(area, vanillaNames);

        if (BossesEverywhere(area) && !area.IsBoss && BossesEverywhereChance(area) == 1 && !area.IsCage) {
            return;
        }

        // All Species Everywhere
        if (settings.Bool(SettingNames.MethodFull)) {
            AddAllSpecies(area, nightOnly, spawnEntries, ref weightSum);
        }
        // NOT All Species Everywhere
        else {
            AddReplacedEntries(area, nightOnly, spawnEntries, spawnEntriesOriginal, ref weightSum);
        }

        if (!_equalizeAreaRarity) {
            PostProcessArea(area, weightSum, nightOnly);
        }
    }

    /// <summary>
    /// Returns <paramref name="name"/> without its <c>Quest_</c> or <c>Quest_X_</c> prefix.
    /// </summary>
    private string StripQuestPrefix(string name) => NamePatterns.QuestNameRegex().Match(name).Groups["name"].Value;

    /// <summary>
    /// Returns the names, without their quest prefix, of the species in the entries of
    /// <paramref name="spawnEntriesOriginal"/> whose weight is not 0. In an area that bosses everywhere added, whose
    /// file name starts with <c>~</c>, the set also gets the boss name of each pal in it that is no boss and has one.
    /// </summary>
    private HashSet<string> VanillaNames(AreaData area, List<SpawnEntry> spawnEntriesOriginal) {
        HashSet<string> vanillaNames = [.. spawnEntriesOriginal.FindAll(x => x.Weight != 0)
            .ConvertAll(x => x.SpawnList.ConvertAll(y => StripQuestPrefix(y.Name)))
            .SelectMany(x => x).Distinct()];

        if (BossesEverywhere(area) && area.Filename.StartsWith('~')) {
            vanillaNames.UnionWith(vanillaNames.ToList()
                .FindAll(x => data.PalData[x].IsPal && !data.PalData[x].IsBoss)
                .ConvertAll(x => data.BossName.TryGetValue(x, out string? bossName) ? bossName : x));
        }

        return vanillaNames;
    }

    /// <summary>
    /// Sets the four pools for <paramref name="area"/>. Under the vanilla restriction without global swap the
    /// original pools become copies of the backups that <see cref="FilterSpawnList"/> cuts to
    /// <paramref name="vanillaNames"/>, and the current pools are copied from them. In the first cage, or in any cage
    /// under that restriction, the original basic pool keeps the entries whose first species has a rarity of at most
    /// the form's cage rarity limit, taken from the restricted pool or from a copy of the backup, and only those whose
    /// first species is a pal unless caged humans are allowed. The current basic pool is copied from it. In the first
    /// egg, or in any egg under that restriction, both original pools keep the entries whose first species is a pal,
    /// taken the same way, and both current pools are copied from them. In the first egg the original boss pool
    /// loses the entries whose first species is <c>GYM_WorldTreeDragon</c>.
    /// </summary>
    private void ResetPools(AreaData area, HashSet<string> vanillaNames) {
        if (settings.Bool(SettingNames.VanillaRestrict) && !settings.Bool(SettingNames.MethodGlobalSwap)) {
            List<SpawnEntry> bossBackupClone = _bossSpawnsOriginalBackup.ConvertAll(x => x.Clone());
            _basicSpawnsOriginal =
                FilterSpawnList(_basicSpawnsOriginalBackup.ConvertAll(x => x.Clone()), false, vanillaNames);
            _bossSpawnsOriginal = FilterSpawnList(bossBackupClone, true, vanillaNames);
            _basicSpawnsCurrent = [.. _basicSpawnsOriginal];
            _bossSpawnsCurrent = [.. _bossSpawnsOriginal];
        }

        if (area.IsCage && (area.Filename == data.FirstCage
            || (settings.Bool(SettingNames.VanillaRestrict) && !settings.Bool(SettingNames.MethodGlobalSwap)))) {
            if (settings.Bool(SettingNames.VanillaRestrict) && !settings.Bool(SettingNames.MethodGlobalSwap)) {
                _basicSpawnsOriginal = _basicSpawnsOriginal
                    .FindAll(x => RarityEx(x.SpawnList[0],
                        settings.Bool(SettingNames.WeightTypeCustom)) <= _maxCageRarity);
            } else {
                _basicSpawnsOriginal = _basicSpawnsOriginalBackup.ConvertAll(x => x.Clone())
                    .FindAll(x => RarityEx(x.SpawnList[0],
                        settings.Bool(SettingNames.WeightTypeCustom)) <= _maxCageRarity);
            }

            if (!settings.Bool(SettingNames.AllowCagedHumans)) {
                _basicSpawnsOriginal =
                    _basicSpawnsOriginal.FindAll(x => data.PalData[x.SpawnList[0].Name].IsPal);
            }

            _basicSpawnsCurrent = [.. _basicSpawnsOriginal];
        }

        if (area.IsEgg && (area.Filename == data.FirstEgg
            || (settings.Bool(SettingNames.VanillaRestrict) && !settings.Bool(SettingNames.MethodGlobalSwap)))) {
            if (settings.Bool(SettingNames.VanillaRestrict) && !settings.Bool(SettingNames.MethodGlobalSwap)) {
                _basicSpawnsOriginal =
                    _basicSpawnsOriginal.FindAll(x => data.PalData[x.SpawnList[0].Name].IsPal);
                _bossSpawnsOriginal = _bossSpawnsOriginal.FindAll(x => data.PalData[x.SpawnList[0].Name].IsPal);
            } else {
                _basicSpawnsOriginal = _basicSpawnsOriginalBackup.ConvertAll(x => x.Clone())
                    .FindAll(x => data.PalData[x.SpawnList[0].Name].IsPal);
                _bossSpawnsOriginal = _bossSpawnsOriginalBackup.ConvertAll(x => x.Clone())
                    .FindAll(x => data.PalData[x.SpawnList[0].Name].IsPal);
            }

            _basicSpawnsCurrent = [.. _basicSpawnsOriginal];
            _bossSpawnsCurrent = [.. _bossSpawnsOriginal];
        }

        if (area.IsEgg && area.Filename == data.FirstEgg) {
            _bossSpawnsOriginal =
                _bossSpawnsOriginal.FindAll(x =>
                    x.SpawnList[0].Name != NameAffixes.TowerBossPrefix + CharacterNames.WorldTreeDragon);
        }
    }

    /// <summary>
    /// Removes from each entry of <paramref name="spawnList"/> the species whose name is not in
    /// <paramref name="vanillaNames"/>. Then removes the entries left without species and, when
    /// <paramref name="bossList"/> is set, the entries without a boss. Returns <paramref name="spawnList"/>.
    /// </summary>
    private List<SpawnEntry> FilterSpawnList(List<SpawnEntry> spawnList, bool bossList, HashSet<string> vanillaNames) {
        spawnList.ForEach(x => x.SpawnList.RemoveAll(y => !vanillaNames.Contains(y.Name)));
        spawnList.RemoveAll(x => x.SpawnList.Count == 0
            || (bossList && !x.SpawnList.Exists(y => data.IsBoss(y))));
        return spawnList;
    }

    /// <summary>
    /// Fills <paramref name="spawnEntries"/> for the all species method through <see cref="AddEntry"/>. The current
    /// pools are copied from the original pools, except in a field boss area without the extended field boss option
    /// that is not the first boss area. A field boss area without that option gets 1 species, any other area as many
    /// as the original boss or basic pool holds. Under vanilla grouping each entry is drawn from the current pool,
    /// refilled from the original pool when empty, counts its species and leaves the pool. Under random grouping the
    /// four 8-up counters are set to 0 and each entry is a group from <see cref="GetRandomGroup"/>. In a boss area
    /// without the multi-boss option each group counts 1, otherwise each species name counts once.
    /// </summary>
    private void AddAllSpecies(AreaData area, bool nightOnly, List<SpawnEntry> spawnEntries, ref long weightSum) {
        // area.filename check for first boss area to reset the lists when changing from non-boss to bosses
        if (!area.IsFieldBoss || settings.Bool(SettingNames.FieldBossExtended) || area.Filename == data.FirstBoss) {
            _basicSpawnsCurrent = [.. _basicSpawnsOriginal];
            _bossSpawnsCurrent = [.. _bossSpawnsOriginal];
        }

        int speciesCount = 0;
        int maxSpecies = area.IsFieldBoss && !settings.Bool(SettingNames.FieldBossExtended)
            ? 1
            : (area.IsBoss ? _bossSpawnsOriginal : _basicSpawnsOriginal)
                .Sum(entry => entry.SpawnList.Count);

        if (settings.Bool(SettingNames.GroupVanilla)) {
            List<SpawnEntry> spawns = area.IsBoss ? _bossSpawnsCurrent : _basicSpawnsCurrent;
            List<SpawnEntry> original = area.IsBoss ? _bossSpawnsOriginal : _basicSpawnsOriginal;

            while (speciesCount < maxSpecies) {
                if (spawns.Count == 0) {
                    spawns.AddRange(original);
                }

                int spawnIndex = _random.Next(0, spawns.Count);
                AddEntry(spawns[spawnIndex], area, nightOnly, spawnEntries, ref weightSum);
                speciesCount += spawns[spawnIndex].SpawnList.Count;
                spawns.RemoveAt(spawnIndex);
            }
        } else if (settings.Bool(SettingNames.GroupRandom)) {
            _palsAdded = _pals8UpAdded = _bossesAdded = _bosses8UpAdded = 0;

            if (area.IsBoss && !settings.Bool(SettingNames.MultiBoss)) {
                while (speciesCount < maxSpecies) {
                    AddEntry(GetRandomGroup(area, nightOnly), area, nightOnly, spawnEntries,
                        ref weightSum);
                    ++speciesCount;
                }
            } else {
                HashSet<string> speciesAdded = [];

                while (speciesCount < maxSpecies) {
                    SpawnEntry spawnEntry = GetRandomGroup(area, nightOnly);
                    AddEntry(spawnEntry, area, nightOnly, spawnEntries, ref weightSum);
                    spawnEntry.SpawnList.ForEach(entry =>
                        speciesCount += speciesAdded.Add(entry.Name) ? 1 : 0);
                }
            }
        }
    }

    /// <summary>
    /// Fills <paramref name="spawnEntries"/> for every randomization method other than all species. Under global swap
    /// <paramref name="spawnEntriesOriginal"/> is first replaced by what <see cref="GlobalSwapEntries"/> returns. The
    /// number of entries to add is 1 in a field boss area without the extended field boss option, else the form's
    /// spawn list size, at least 1, under the custom size method, else the count of
    /// <paramref name="spawnEntriesOriginal"/> at that point. For each, under global swap
    /// <see cref="AddSwappedEntry"/> adds the replacement of the entry of <paramref name="spawnEntriesOriginal"/> at
    /// that position, otherwise <see cref="AddDrawnEntry"/> adds an entry.
    /// </summary>
    private void AddReplacedEntries(AreaData area, bool nightOnly, List<SpawnEntry> spawnEntries,
        List<SpawnEntry> spawnEntriesOriginal, ref long weightSum) {
        if (settings.Bool(SettingNames.MethodGlobalSwap)) {
            spawnEntriesOriginal = GlobalSwapEntries(area, spawnEntriesOriginal);
        }

        int entryCount = area.IsFieldBoss && !settings.Bool(SettingNames.FieldBossExtended)
            ? 1
            : (settings.Bool(SettingNames.MethodCustomSize) ? _spawnListSize : spawnEntriesOriginal.Count);

        for (int i = 0; i < entryCount; ++i) {
            if (settings.Bool(SettingNames.MethodGlobalSwap)) {
                SpawnEntry spawnEntry = spawnEntriesOriginal[i];

                AddSwappedEntry(spawnEntry, area, nightOnly, spawnEntries, ref weightSum);
            } else {
                AddDrawnEntry(area, nightOnly, spawnEntries, ref weightSum);
            }
        }
    }

    /// <summary>
    /// Returns the entries of <paramref name="spawnEntriesOriginal"/> that global swap replaces: those whose first
    /// species is not <c>RowName</c>, in an egg only those whose first species is no boss, and in an area that bosses
    /// everywhere added, whose file name starts with <c>~</c>, only those whose first species is a pal with a boss
    /// name. Their first species then gets that boss name.
    /// </summary>
    private List<SpawnEntry> GlobalSwapEntries(AreaData area, List<SpawnEntry> spawnEntriesOriginal) {
        spawnEntriesOriginal = spawnEntriesOriginal.FindAll(x => x.SpawnList[0].Name != UnrealNames.RowName);

        if (area.IsEgg) {
            spawnEntriesOriginal = spawnEntriesOriginal.FindAll(x => !data.IsBoss(x.SpawnList[0]));
        }

        if (BossesEverywhere(area) && area.Filename.StartsWith('~')) {
            spawnEntriesOriginal = spawnEntriesOriginal
                .FindAll(x => data.PalData[x.SpawnList[0].Name].IsPal
                    && data.BossName.ContainsKey(x.SpawnList[0].Name))
                .ConvertAll(x => {
                    x.SpawnList[0].Name = data.BossName[x.SpawnList[0].Name];
                    return x;
                });
        }

        return spawnEntriesOriginal;
    }

    /// <summary>
    /// Adds the global swap replacement of the first species of <paramref name="spawnEntry"/> to
    /// <paramref name="spawnEntries"/> through <see cref="AddEntry"/>. In an egg, or in a cage when caged humans are
    /// not allowed, a stored replacement whose first species is no pal is dropped first. A species without a
    /// replacement gets one: under vanilla grouping an entry drawn from the current pool, refilled from the original
    /// pool when empty, which then leaves the pool, and under random grouping a group from
    /// <see cref="GetRandomGroup"/>.
    /// </summary>
    private void AddSwappedEntry(SpawnEntry spawnEntry, AreaData area, bool nightOnly, List<SpawnEntry> spawnEntries,
        ref long weightSum) {
        if ((area.IsEgg || area.IsCage && !settings.Bool(SettingNames.AllowCagedHumans))
            && _swapMap.TryGetValue(spawnEntry.SpawnList[0].Name, out SpawnEntry? value)
            && !data.PalData[value.SpawnList[0].Name].IsPal) {
            _swapMap.Remove(spawnEntry.SpawnList[0].Name);
        }

        if (!_swapMap.ContainsKey(spawnEntry.SpawnList[0].Name)) {
            if (settings.Bool(SettingNames.GroupVanilla)) {
                List<SpawnEntry> spawns = area.IsBoss ? _bossSpawnsCurrent : _basicSpawnsCurrent;
                List<SpawnEntry> original = area.IsBoss
                    ? _bossSpawnsOriginal : _basicSpawnsOriginal;

                if (spawns.Count == 0) {
                    spawns.AddRange(original);
                }

                int spawnIndex = _random.Next(0, spawns.Count);
                SpawnEntry newValue = spawns[spawnIndex];
                spawns.RemoveAt(spawnIndex);
                _swapMap.Add(spawnEntry.SpawnList[0].Name, newValue);
            } else if (settings.Bool(SettingNames.GroupRandom)) {
                _swapMap.Add(spawnEntry.SpawnList[0].Name, GetRandomGroup(area, nightOnly));
            }
        }

        AddEntry(_swapMap[spawnEntry.SpawnList[0].Name], area, nightOnly, spawnEntries,
            ref weightSum);
    }

    /// <summary>
    /// Adds one entry to <paramref name="spawnEntries"/> through <see cref="AddEntry"/>. Under vanilla grouping it is
    /// drawn from the current boss or basic pool of <paramref name="area"/>, refilled from the original pool when
    /// empty, and then leaves the pool. Under random grouping it is a group from <see cref="GetRandomGroup"/>.
    /// </summary>
    private void AddDrawnEntry(AreaData area, bool nightOnly, List<SpawnEntry> spawnEntries, ref long weightSum) {
        if (settings.Bool(SettingNames.GroupVanilla)) {
            List<SpawnEntry> spawns = area.IsBoss ? _bossSpawnsCurrent : _basicSpawnsCurrent;
            List<SpawnEntry> original = area.IsBoss ? _bossSpawnsOriginal : _basicSpawnsOriginal;

            if (spawns.Count == 0) {
                spawns.AddRange(original);
            }

            int spawnIndex = _random.Next(0, spawns.Count);
            AddEntry(spawns[spawnIndex], area, nightOnly, spawnEntries, ref weightSum);
            spawns.RemoveAt(spawnIndex);
        } else if (settings.Bool(SettingNames.GroupRandom)) {
            AddEntry(GetRandomGroup(area, nightOnly), area, nightOnly, spawnEntries,
                ref weightSum);
        }
    }

    /// <summary>
    /// Adds a new entry with the species of <paramref name="value"/> to <paramref name="spawnEntries"/> through
    /// <see cref="CreateEntry"/>. Its weight comes from <see cref="CustomEntryWeight"/> under the form's custom
    /// weight option, else it is its start weight times the average <see cref="WeightScale"/> of its species.
    /// <see cref="ApplyNightOnly"/> may mark the entry night-only and scale that weight. The entry keeps the weight,
    /// or <see cref="int.MaxValue"/> when it does not fit an <see cref="int"/>, and at least 1, and the weight is
    /// added to <paramref name="weightSum"/>. Generates the levels with <see cref="LevelMultiplier"/> unless the
    /// run equalizes the rarity of areas. Outside a cage or an egg it ends with <see cref="SortAndCountSpawns"/>.
    /// </summary>
    private void AddEntry(SpawnEntry value, AreaData area, bool nightOnly, List<SpawnEntry> spawnEntries,
        ref long weightSum) {
        SpawnEntry spawnEntry = CreateEntry(value, area, spawnEntries);
        long weight = spawnEntry.Weight;

        if (settings.Bool(SettingNames.WeightTypeCustom)) {
            weight = CustomEntryWeight(spawnEntry);
        } else {
            weight = Convert.ToInt64(weight * spawnEntry.SpawnList.Sum(WeightScale)
                / spawnEntry.SpawnList.Count);
        }

        ApplyNightOnly(spawnEntry, area, nightOnly, ref weight);

        try {
            spawnEntry.Weight = Convert.ToInt32(weight);
        } catch (OverflowException) {
            spawnEntry.Weight = int.MaxValue;
        }

        spawnEntry.Weight = Math.Max(1, spawnEntry.Weight);
        weightSum += spawnEntry.Weight;

        if (!_equalizeAreaRarity) {
            GenerateLevels(spawnEntry, area, spawnData => LevelMultiplier(spawnData, area));
        }

        if (area.IsCage || area.IsEgg) {
            return;
        }

        SortAndCountSpawns(spawnEntry, area);
    }

    /// <summary>
    /// Returns a new entry with copies of the species of <paramref name="value"/> and their levels. Its weight is
    /// drawn from the form's uniform weight range under the uniform weight option, else it is 10. In a cage or an
    /// egg of <paramref name="area"/> each count is 1 and only the first species stays. Adds the entry to
    /// <paramref name="spawnEntries"/>.
    /// </summary>
    private SpawnEntry CreateEntry(SpawnEntry value, AreaData area, List<SpawnEntry> spawnEntries) {
        SpawnEntry spawnEntry = new()
        {
            Weight = settings.Bool(SettingNames.WeightTypeUniform)
                ? _random.Next(_weightUniformMin, _weightUniformMax + 1) : 10,
            SpawnList = value.SpawnList.ConvertAll(spawnData =>
                new SpawnData(spawnData.Name, area.IsCage || area.IsEgg ? 1 : spawnData.MinCount,
                    area.IsCage || area.IsEgg ? 1 : spawnData.MaxCount)
                {
                    MinLevel = spawnData.MinLevel,
                    MaxLevel = spawnData.MaxLevel
                })
        };

        if ((area.IsCage || area.IsEgg) && spawnEntry.SpawnList.Count > 1) {
            spawnEntry.SpawnList.RemoveRange(1, spawnEntry.SpawnList.Count - 1);
        }

        spawnEntries.Add(spawnEntry);
        return spawnEntry;
    }

    /// <summary>
    /// Returns the weight of <paramref name="spawnEntry"/> by the form's group weight mode, from the custom weights
    /// of its species, or of its bosses alone under the form's prioritize boss option when it has any. The weight of
    /// one species is <see cref="CustomWeight"/> of its <see cref="Rarity"/> times its <see cref="WeightScale"/>.
    /// The modes take the sum, the average, the minimum or the maximum of these weights, the weight of the species
    /// with the lowest or the highest rarity, or the weight of the average rarity and the average scale, rounded,
    /// blended, or blended only from rarity 10 on. Throws for a mode it does not know, and when the lowest or the
    /// highest rarity mode finds no species.
    /// </summary>
    private long CustomEntryWeight(SpawnEntry spawnEntry) {
        var spawnList = spawnEntry.SpawnList;

        if (settings.Bool(SettingNames.WeightPrioritizeBoss)) {
            var bossList = spawnList.Where(data.IsBoss);

            if (bossList.Any()) {
                spawnList = [.. bossList];
            }
        }

        float averageRarity = spawnList.Sum(Rarity) / (float)spawnList.Count;

        long weight = settings.Choice(SettingNames.WeightCustomMode) switch {
            string x when x == "Weight Sum" =>
                spawnList.Sum(spawnData =>
                    Convert.ToInt64(CustomWeight(Rarity(spawnData), false, WeightScale(spawnData)))),
            string x when x == "Weight Average" =>
                Convert.ToInt64(spawnList.Sum(spawnData => Convert.ToInt64(
                    CustomWeight(Rarity(spawnData), false, WeightScale(spawnData))))
                    / (float)spawnList.Count),
            string x when x == "Weight Minimum" =>
                spawnList.Min(spawnData =>
                    Convert.ToInt64(CustomWeight(Rarity(spawnData), false, WeightScale(spawnData)))),
            string x when x == "Weight Maximum" =>
                spawnList.Max(spawnData =>
                    Convert.ToInt64(CustomWeight(Rarity(spawnData), false, WeightScale(spawnData)))),
            string x when x == "Rarity Minimum" =>
                spawnList.MinBy(Rarity) is SpawnData spawnData
                ? Convert.ToInt64(CustomWeight(Rarity(spawnData), false, WeightScale(spawnData)))
                : throw new Exception("Group Weight Mode: 'Rarity Minimum' failed."),
            string x when x == "Rarity Maximum" =>
                spawnList.MaxBy(Rarity) is SpawnData spawnData
                ? Convert.ToInt64(CustomWeight(Rarity(spawnData), false, WeightScale(spawnData)))
                : throw new Exception("Group Weight Mode: 'Rarity Maximum' failed."),
            string x when x == "Rarity Average (Rounded)" => Convert.ToInt64(CustomWeight(
                spawnList.Sum(Rarity) / (float)spawnList.Count, false,
                spawnList.Sum(WeightScale) / spawnList.Count)),
            string x when x == "Rarity Average (Blend Fractions)" => Convert.ToInt64(CustomWeight(
                spawnList.Sum(Rarity) / (float)spawnList.Count, true,
                spawnList.Sum(WeightScale) / spawnList.Count)),
            string x when x == "Rarity Average (Blend 10 to 20)" =>
                Convert.ToInt64(CustomWeight(averageRarity, averageRarity >= 10,
                spawnList.Sum(WeightScale) / spawnList.Count)),
            _ => throw new Exception(
                $"Unsupported Group Weight Mode '{settings.Choice(SettingNames.WeightCustomMode)}'"),
        };
        return weight;
    }

    /// <summary>
    /// Marks <paramref name="spawnEntry"/> night-only when <paramref name="nightOnly"/> is set and its first species
    /// is a nocturnal pal. A marked entry also has <paramref name="weight"/> multiplied by the form's night-only
    /// weight, unless the form's custom weight and adjust probability options are both on, its vanilla plus option
    /// is on, or <paramref name="area"/> gets bosses everywhere and is no boss area.
    /// </summary>
    private void ApplyNightOnly(SpawnEntry spawnEntry, AreaData area, bool nightOnly, ref long weight) {
        if (data.PalData[spawnEntry.SpawnList[0].Name].Nocturnal
            && data.PalData[spawnEntry.SpawnList[0].Name].IsPal && nightOnly) {
            spawnEntry.NightOnly = true;

            if ((!settings.Bool(SettingNames.WeightTypeCustom) || !settings.Bool(SettingNames.WeightAdjustProbability))
                && !settings.Bool(SettingNames.VanillaPlus)
                && (!BossesEverywhere(area) || area.IsBoss)) {
                weight = Convert.ToInt64(weight * _weightNightOnly);
            }
        }
    }

    /// <summary>
    /// Under the form's random group option, sorts the species of <paramref name="spawnEntry"/> with bosses first,
    /// then pals, then by falling <see cref="Rarity"/>. Then sets the counts of each species: the form's base count
    /// range unless the vanilla group option is on, times <see cref="CountMultiplier"/> for
    /// <paramref name="area"/>, clamped to the form's range for the first species or for the others, each with its
    /// own range for bosses. Under the form's minimum one count solo option, the first minimum of an entry with one
    /// species is at least 1.
    /// </summary>
    private void SortAndCountSpawns(SpawnEntry spawnEntry, AreaData area) {
        if (settings.Bool(SettingNames.GroupRandom)) {
            spawnEntry.SpawnList.Sort((x, y) => {
                if (data.IsBoss(x) != data.IsBoss(y)) {
                    return (data.IsBoss(y) ? 1 : 0) - (data.IsBoss(x) ? 1 : 0);
                }

                if (data.IsPal(x) != data.IsPal(y)) {
                    return (data.IsPal(y) ? 1 : 0) - (data.IsPal(x) ? 1 : 0);
                }

                return Rarity(y) - Rarity(x);
            });
        }

        for (int i = 0; i < spawnEntry.SpawnList.Count; ++i) {
            SpawnData spawnData = spawnEntry.SpawnList[i];

            if (!settings.Bool(SettingNames.GroupVanilla)) {
                spawnData.MinCount = _baseCountMin;
                spawnData.MaxCount = _baseCountMax;
            }

            float countMultiplier = CountMultiplier(spawnData, area);
            int min = data.IsBoss(spawnData) ? _countClampBossMin : _countClampMin;
            int max = data.IsBoss(spawnData) ? _countClampBossMax : _countClampMax;
            int firstMin = data.IsBoss(spawnData) ? _countClampFirstBossMin : _countClampFirstMin;
            int firstMax = data.IsBoss(spawnData) ? _countClampFirstBossMax : _countClampFirstMax;

            if (settings.Bool(SettingNames.MinOneCountSolo) && spawnEntry.SpawnList.Count == 1) {
                firstMin = Math.Max(1, firstMin);
            }

            if (i == 0) {
                spawnData.MinCount =
                    Math.Clamp(Convert.ToInt32(spawnData.MinCount * countMultiplier), firstMin, firstMax);
                spawnData.MaxCount =
                    Math.Clamp(Convert.ToInt32(spawnData.MaxCount * countMultiplier), firstMin, firstMax);
            } else {
                spawnData.MinCount =
                    Math.Clamp(Convert.ToInt32(spawnData.MinCount * countMultiplier), min, max);
                spawnData.MaxCount =
                    Math.Clamp(Convert.ToInt32(spawnData.MaxCount * countMultiplier), min, max);
            }
        }
    }

    /// <summary>
    /// Draws a random group for <paramref name="area"/>. The run calls it only with the form's random group option.
    /// <see cref="Rarity8UpSanityCheck"/> adds the first species from the boss lists in a boss area, else from the
    /// basic lists. A cage or an egg gets only that species. Otherwise the group draws from the boss lists in a boss
    /// area with the form's multi-boss option, else from the basic lists. When their original list is not empty,
    /// unless the form's rarity 8 or more solo option is on and the first species passes <see cref="Rarity8Up"/>,
    /// draws a group size from the form's boss group range in a boss area, else from its group range, and fills the
    /// group to that size: with <see cref="AddFilteredSpecies"/> when <paramref name="nightOnly"/> is set, the form
    /// does not mix humans and pals, or it has a rarity 8 or more, separate aggressive humans or separate flying
    /// option on, else with <see cref="NextSpecies"/>. Outside a cage or an egg it ends with
    /// <see cref="SetBossLevelsAndCounters"/>. Returns the group.
    /// </summary>
    private SpawnEntry GetRandomGroup(AreaData area, bool nightOnly) {
        SpawnEntry spawnEntry = new();

        List<SpawnEntry> spawns = _basicSpawnsCurrent;
        List<SpawnEntry> original = _basicSpawnsOriginal;

        if (area.IsBoss) {
            Rarity8UpSanityCheck(_bossSpawnsCurrent, _bossSpawnsOriginal,
                settings.Bool(SettingNames.MultiBoss) ? _maxGroupBoss : 1, true, area, spawnEntry);

            if (settings.Bool(SettingNames.MultiBoss)) {
                spawns = _bossSpawnsCurrent;
                original = _bossSpawnsOriginal;
            }
        } else {
            Rarity8UpSanityCheck(_basicSpawnsCurrent, _basicSpawnsOriginal, _maxGroup, false, area, spawnEntry);
        }

        if (area.IsCage || area.IsEgg) {
            return spawnEntry;
        }

        if (original.Count != 0 && !(settings.Bool(SettingNames.Rarity8UpSolo) && Rarity8Up(spawnEntry.SpawnList[0]))) {
            int groupSize = area.IsBoss
                ? _random.Next(_minGroupBoss, _maxGroupBoss + 1)
                : _random.Next(_minGroup, _maxGroup + 1);

            if (nightOnly || !settings.Bool(SettingNames.MixHumanAndPal) || settings.Bool(SettingNames.Rarity8UpSolo)
                || settings.Bool(SettingNames.Rarity8UpSanity) || settings.Bool(SettingNames.SeparateAggroHumans)
                || settings.Bool(SettingNames.SeparateFlying)
                ) {
                AddFilteredSpecies(spawnEntry, spawns, original, groupSize, nightOnly);
            } else {
                while (spawnEntry.SpawnList.Count < groupSize) {
                    spawnEntry.SpawnList.Add(NextSpecies(spawns, original, spawnEntry.SpawnList));
                }
            }
        }

        SetBossLevelsAndCounters(spawnEntry, area);

        return spawnEntry;
    }

    /// <summary>
    /// Draws one species from <paramref name="spawns"/> with the random source and removes its entry. Draws among
    /// the entries whose first species has a name that no species of <paramref name="currentSpawns"/> has, or among
    /// all entries when it is null. When there is none, refills <paramref name="spawns"/> from
    /// <paramref name="original"/>: if <paramref name="currentSpawns"/> is set and holds the name of the first
    /// species of every entry of <paramref name="original"/>, it stops leaving out those names and refills
    /// <paramref name="spawns"/> only when it is empty, else it empties <paramref name="spawns"/> and refills it.
    /// Returns a new species with the name of the first species of the drawn entry.
    /// </summary>
    private SpawnData NextSpecies(List<SpawnEntry> spawns, List<SpawnEntry> original,
        List<SpawnData>? currentSpawns = null) {
        IEnumerable<KeyValuePair<int, string>> IndexedSpawns() =>
            spawns.Select((x, i) => new KeyValuePair<int, string>(i, x.SpawnList[0].Name));

        var indexedSpawns = IndexedSpawns();

        IEnumerable<KeyValuePair<int, string>> SpawnsUsed() =>
            currentSpawns != null
            ? indexedSpawns.Where(entry =>
                !currentSpawns.Exists(spawnData => entry.Value == spawnData.Name))
            : indexedSpawns;

        var spawnsUsed = SpawnsUsed();

        if (!spawnsUsed.Any()) {
            if (currentSpawns != null && !original.Exists(entry =>
                !currentSpawns.Exists(spawnData => entry.SpawnList[0].Name == spawnData.Name))) {
                currentSpawns = null;

                if (!indexedSpawns.Any()) {
                    spawns.AddRange(original);
                }
            } else {
                spawns.Clear();
                spawns.AddRange(original);
            }

            indexedSpawns = IndexedSpawns();
            spawnsUsed = SpawnsUsed();
        }

        var spawnsUsedList = spawnsUsed.ToList();
        var nextElement = spawnsUsedList[_random.Next(spawnsUsedList.Count)];
        string name = nextElement.Value;
        spawns.RemoveAt(nextElement.Key);

        return new(name);
    }

    /// <summary>
    /// Returns the entries of <paramref name="spawns"/> whose first species passes <see cref="Rarity8Up"/>.
    /// </summary>
    private List<SpawnEntry> FilterRarity8Up(List<SpawnEntry> spawns) =>
        spawns.FindAll(x => Rarity8Up(x.SpawnList[0]));

    /// <summary>
    /// Adds the first species to <paramref name="spawnEntry"/>. When <paramref name="area"/> is no cage and no egg
    /// and <see cref="ShouldAdd8UpPal"/> holds for <paramref name="original"/>, <paramref name="maxGroup"/> and
    /// <paramref name="isBoss"/>, draws it with <see cref="NextSpecies"/> from the entries of
    /// <paramref name="spawns"/> and <paramref name="original"/> that <see cref="FilterRarity8Up"/> returns, and
    /// removes from <paramref name="spawns"/> the first entry whose first species has the drawn name. Else draws it
    /// with <see cref="NextSpecies"/> from <paramref name="spawns"/> and <paramref name="original"/>.
    /// </summary>
    private void Rarity8UpSanityCheck(List<SpawnEntry> spawns, List<SpawnEntry> original, int maxGroup,
        bool isBoss, AreaData area, SpawnEntry spawnEntry) {
        if (!area.IsCage && !area.IsEgg && ShouldAdd8UpPal(original, maxGroup, isBoss)) {
            var filteredSpawns = FilterRarity8Up(spawns);
            var filteredOriginal = FilterRarity8Up(original);

            spawnEntry.SpawnList.Add(NextSpecies(filteredSpawns, filteredOriginal));
            spawns.Remove(spawns.Find(x => x.SpawnList[0].Name == spawnEntry.SpawnList[0].Name)!);
        } else {
            spawnEntry.SpawnList.Add(NextSpecies(spawns, original));
        }
    }

    /// <summary>
    /// Fills <paramref name="spawnEntry"/> to <paramref name="groupSize"/> species from filtered copies of
    /// <paramref name="spawns"/> and <paramref name="original"/>. Filters the copies with
    /// <see cref="ApplyBaseFilters"/>, then with <see cref="SeparateAggroHumanFilter"/> under the form's separate
    /// aggressive humans option. Under its rarity 8 or more solo option it keeps the entries without a species that
    /// passes <see cref="Rarity8Up"/>, else under its rarity 8 or more check it applies
    /// <see cref="Rarity8UpFilter"/>. Nothing more happens when the filtered copy of <paramref name="original"/> is
    /// empty. Otherwise it draws each species with <see cref="NextSpecies"/>, and after each draw applies each of the
    /// two filters again, under its option, while it has not applied yet. Then it refills an empty
    /// <paramref name="spawns"/> from <paramref name="original"/>. Under the form's rarity 8 or more check without
    /// its solo option, when a species after the first has no entry in <paramref name="spawns"/> with its name first,
    /// it adds the entries of <paramref name="original"/> whose first species does not pass
    /// <see cref="Rarity8Up"/> and has no entry there yet. Last, it removes from <paramref name="spawns"/> each entry
    /// whose first species has the name of a species after the first of the group.
    /// </summary>
    private void AddFilteredSpecies(SpawnEntry spawnEntry, List<SpawnEntry> spawns, List<SpawnEntry> original,
        int groupSize, bool nightOnly) {
        List<SpawnEntry> spawnsUsed = [.. spawns];
        List<SpawnEntry> originalsUsed = [.. original];

        ApplyBaseFilters(spawnEntry, nightOnly, ref spawnsUsed, ref originalsUsed);

        bool separateAggroHumansApplied = false;

        if (settings.Bool(SettingNames.SeparateAggroHumans)) {
            SeparateAggroHumanFilter(spawnEntry, ref separateAggroHumansApplied, ref spawnsUsed, ref originalsUsed);
        }

        bool rarity8UpFilterApplied = false;

        if (settings.Bool(SettingNames.Rarity8UpSolo)) {
            FilterGroupsByCondition(entry => !entry.SpawnList.Exists(x => Rarity8Up(x)),
                ref spawnsUsed, ref originalsUsed);
            rarity8UpFilterApplied = true;
        } else if (settings.Bool(SettingNames.Rarity8UpSanity)) {
            Rarity8UpFilter(spawnEntry, ref rarity8UpFilterApplied, ref spawnsUsed, ref originalsUsed);
        }

        if (originalsUsed.Count != 0) {
            while (spawnEntry.SpawnList.Count < groupSize) {
                spawnEntry.SpawnList.Add(NextSpecies(spawnsUsed, originalsUsed,
                    spawnEntry.SpawnList));

                if (settings.Bool(SettingNames.SeparateAggroHumans) && !separateAggroHumansApplied) {
                    SeparateAggroHumanFilter(spawnEntry, ref separateAggroHumansApplied, ref spawnsUsed,
                        ref originalsUsed);
                }

                if (settings.Bool(SettingNames.Rarity8UpSanity) && !rarity8UpFilterApplied) {
                    Rarity8UpFilter(spawnEntry, ref rarity8UpFilterApplied, ref spawnsUsed, ref originalsUsed);
                }
            }

            if (spawns.Count == 0) {
                spawns.AddRange(original);
            }

            if (!settings.Bool(SettingNames.Rarity8UpSolo) && settings.Bool(SettingNames.Rarity8UpSanity)
                && !spawnEntry.SpawnList[1..].All(x =>
                    spawns.Exists(y => y.SpawnList[0].Name == x.Name))) {
                spawns.AddRange(original.Where(x => !Rarity8Up(x.SpawnList[0])
                    && !spawns.Exists(y => y.SpawnList[0].Name == x.SpawnList[0].Name)));
            }

            spawns.RemoveAll(entry => spawnEntry.SpawnList[1..]
                .Exists(spawnData => entry.SpawnList[0].Name == spawnData.Name));
        }
    }

    /// <summary>
    /// Filters <paramref name="spawnsUsed"/> and <paramref name="originalsUsed"/> with
    /// <see cref="SeparateGroupsByCondition"/>: by whether the first species is a nocturnal pal when
    /// <paramref name="nightOnly"/> is set, by whether it is a pal when the form does not mix humans and pals, and by
    /// whether its name is a flying name under the form's separate flying option.
    /// </summary>
    private void ApplyBaseFilters(SpawnEntry spawnEntry, bool nightOnly, ref List<SpawnEntry> spawnsUsed,
        ref List<SpawnEntry> originalsUsed) {
        if (nightOnly) {
            SeparateGroupsByCondition(entry => data.PalData[entry.SpawnList[0].Name].Nocturnal
                && data.PalData[entry.SpawnList[0].Name].IsPal, spawnEntry, ref spawnsUsed, ref originalsUsed);
        }

        if (!settings.Bool(SettingNames.MixHumanAndPal)) {
            SeparateGroupsByCondition(entry => data.PalData[entry.SpawnList[0].Name].IsPal,
                spawnEntry, ref spawnsUsed, ref originalsUsed);
        }

        if (settings.Bool(SettingNames.SeparateFlying)) {
            SeparateGroupsByCondition(entry => data.FlyingNames.Contains(entry.SpawnList[0].Name),
                spawnEntry, ref spawnsUsed, ref originalsUsed);
        }
    }

    /// <summary>
    /// Filters <paramref name="spawnsUsed"/> and <paramref name="originalsUsed"/> by the last species of
    /// <paramref name="spawnEntry"/>. When it is no pal and its AI response is not <c>Kill_All</c>, keeps the entries
    /// whose first species is no boss and has none of the AI responses <c>Kill_All</c>, <c>Warlike</c> and
    /// <c>Boss</c>. Otherwise, when it has one of those three AI responses or is a boss, keeps the entries whose first
    /// species is a pal or has the AI response <c>Kill_All</c>. Sets <paramref name="separateAggroHumansApplied"/>
    /// when it filtered.
    /// </summary>
    private void SeparateAggroHumanFilter(SpawnEntry spawnEntry, ref bool separateAggroHumansApplied,
        ref List<SpawnEntry> spawnsUsed, ref List<SpawnEntry> originalsUsed) {
        if (!data.IsPal(spawnEntry.SpawnList[^1])
            && data.PalData[spawnEntry.SpawnList[^1].Name].AIResponse != CharacterNames.KillAllResponse) {
            FilterGroupsByCondition(entry =>
                data.PalData[entry.SpawnList[0].Name].AIResponse != CharacterNames.KillAllResponse
                && data.PalData[entry.SpawnList[0].Name].AIResponse != CharacterNames.WarlikeResponse
                && data.PalData[entry.SpawnList[0].Name].AIResponse != CharacterNames.BossResponse
                && !data.IsBoss(entry.SpawnList[0]), ref spawnsUsed, ref originalsUsed);
            separateAggroHumansApplied = true;
        } else if (data.PalData[spawnEntry.SpawnList[^1].Name].AIResponse == CharacterNames.KillAllResponse
                  || data.PalData[spawnEntry.SpawnList[^1].Name].AIResponse == CharacterNames.WarlikeResponse
                  || data.PalData[spawnEntry.SpawnList[^1].Name].AIResponse == CharacterNames.BossResponse
                  || data.IsBoss(spawnEntry.SpawnList[^1])) {
            FilterGroupsByCondition(entry =>
                data.PalData[entry.SpawnList[0].Name].IsPal
                || data.PalData[entry.SpawnList[0].Name].AIResponse == CharacterNames.KillAllResponse,
                ref spawnsUsed, ref originalsUsed);
            separateAggroHumansApplied = true;
        }
    }

    /// <summary>
    /// When the last species of <paramref name="spawnEntry"/> passes <see cref="Rarity8Up"/>, keeps the entries of
    /// <paramref name="spawnsUsed"/> and <paramref name="originalsUsed"/> without a species that passes it and sets
    /// <paramref name="rarity8UpFilterApplied"/>.
    /// </summary>
    private void Rarity8UpFilter(SpawnEntry spawnEntry, ref bool rarity8UpFilterApplied,
        ref List<SpawnEntry> spawnsUsed, ref List<SpawnEntry> originalsUsed) {
        if (Rarity8Up(spawnEntry.SpawnList[^1])) {
            FilterGroupsByCondition(entry => !entry.SpawnList.Exists(x => Rarity8Up(x)),
                ref spawnsUsed, ref originalsUsed);
            rarity8UpFilterApplied = true;
        }
    }

    /// <summary>
    /// Replaces <paramref name="spawnsUsed"/> and <paramref name="originalsUsed"/> with new lists of their entries
    /// that meet <paramref name="condition"/>.
    /// </summary>
    private void FilterGroupsByCondition(Func<SpawnEntry, bool> condition, ref List<SpawnEntry> spawnsUsed,
        ref List<SpawnEntry> originalsUsed) {
        spawnsUsed = spawnsUsed.FindAll(entry => condition(entry));
        originalsUsed = originalsUsed.FindAll(entry => condition(entry));
    }

    /// <summary>
    /// With <see cref="FilterGroupsByCondition"/>, keeps the entries of <paramref name="spawnsUsed"/> and
    /// <paramref name="originalsUsed"/> that meet <paramref name="condition"/> when <paramref name="spawnEntry"/>
    /// meets it, else those that do not.
    /// </summary>
    private void SeparateGroupsByCondition(Func<SpawnEntry, bool> condition, SpawnEntry spawnEntry,
        ref List<SpawnEntry> spawnsUsed, ref List<SpawnEntry> originalsUsed) {
        if (condition(spawnEntry)) {
            FilterGroupsByCondition(condition, ref spawnsUsed, ref originalsUsed);
        } else {
            FilterGroupsByCondition(entry => !condition(entry), ref spawnsUsed, ref originalsUsed);
        }
    }

    /// <summary>
    /// When <paramref name="area"/> is a boss area, the form's multi-boss option is off and
    /// <paramref name="spawnEntry"/> has more than one species, sets the levels of its first species to the boss
    /// level range and those of the others to the add level range. Then adds one per species of the entry to the
    /// run's count of bosses that pass <see cref="Rarity8Up"/>, of other species that pass it, of other bosses or
    /// of other species.
    /// </summary>
    private void SetBossLevelsAndCounters(SpawnEntry spawnEntry, AreaData area) {
        if (area.IsBoss && spawnEntry.SpawnList.Count > 1 && !settings.Bool(SettingNames.MultiBoss)) {
            spawnEntry.SpawnList[0].MinLevel = _minBossLevel;
            spawnEntry.SpawnList[0].MaxLevel = _maxBossLevel;
            spawnEntry.SpawnList[1..].ForEach(spawnData => {
                spawnData.MinLevel = _minAddLevel;
                spawnData.MaxLevel = _maxAddLevel;
            });
        }

        foreach (var spawnData in spawnEntry.SpawnList) {
            if (Rarity8Up(spawnData)) {
                if (data.IsBoss(spawnData)) {
                    ++_bosses8UpAdded;
                } else {
                    ++_pals8UpAdded;
                }
            } else {
                if (data.IsBoss(spawnData)) {
                    ++_bossesAdded;
                } else {
                    ++_palsAdded;
                }
            }
        }
    }

    /// <summary>
    /// Fits the entries <paramref name="spawnEntries"/> of <paramref name="area"/> to the form's options. With the
    /// form's no randomization method, removes every species whose name is not allowed. Removes every entry left
    /// without species, sets the egg respawn time of an egg area to the form's, and clears the night-only flag of
    /// each entry when the form's night-only option for the area is off. Then applies
    /// <see cref="ApplyVanillaLevelsAndCounts"/> to each species of every entry whose first species is not
    /// <c>RowName</c>.
    /// </summary>
    /// <returns>True when a species, an entry, the egg respawn time, a night-only flag, a level or a count
    /// changed.</returns>
    private bool FilterVanillaSpawns(List<SpawnEntry> spawnEntries, AreaData area) {
        int changes = 0;

        foreach (SpawnEntry spawnEntry in spawnEntries) {
            changes += spawnEntry.SpawnList.RemoveAll(spawnData => !_allowedNames.Contains(spawnData.Name)
                && settings.Bool(SettingNames.MethodNone));
        }

        changes += spawnEntries.RemoveAll(entry => entry.SpawnList.Count == 0);

        if (area.IsEgg && area.EggRespawnTime != _eggRespawnTime) {
            ++changes;
            area.EggRespawnTime = _eggRespawnTime;
        }

        foreach (SpawnEntry spawnEntry in spawnEntries) {
            if (NightOnly(area, false)) {
                changes += spawnEntry.NightOnly == true ? 1 : 0;
                spawnEntry.NightOnly = false;
            }

            if (spawnEntry.SpawnList[0].Name == UnrealNames.RowName) {
                continue;
            }

            float firstAverage = 0;

            for (int i = 0; i < spawnEntry.SpawnList.Count; ++i) {
                ApplyVanillaLevelsAndCounts(spawnEntry, area, i, ref firstAverage, ref changes);
            }
        }

        return changes != 0;
    }

    /// <summary>
    /// Scales the levels and counts of the species at <paramref name="spawnIndex"/> in
    /// <paramref name="spawnEntry"/> for the kind of <paramref name="area"/>. The levels go through
    /// <see cref="ApplyLevelRange"/> around their own average, or, for a species that is no boss after the first one
    /// in a boss area with the form's forced add level, around <paramref name="firstAverage"/> times the form's boss
    /// add level percentage. Multiplies the counts and clamps them to the form's count limits for a first or a later
    /// species. Stores the average of the first species in <paramref name="firstAverage"/>, and adds one to
    /// <paramref name="changes"/> for every level or count that changed.
    /// </summary>
    private void ApplyVanillaLevelsAndCounts(SpawnEntry spawnEntry, AreaData area, int spawnIndex,
        ref float firstAverage, ref int changes) {
        SpawnData spawnData = spawnEntry.SpawnList[spawnIndex];
        int originalMin = spawnData.MinLevel;
        int originalMax = spawnData.MaxLevel;
        int originalCountMin = spawnData.MinCount;
        int originalCountMax = spawnData.MaxCount;
        float range = spawnData.MaxLevel - spawnData.MinLevel;
        float average;

        if (settings.Bool(SettingNames.ForceAddLevel) && area.IsBoss && spawnIndex > 0 && !data.IsBoss(spawnData)) {
            average = firstAverage * settings.Int(SettingNames.BossAddLevel) / 100;
        } else {
            average = (spawnData.MaxLevel + spawnData.MinLevel) / 2.0f;
        }

        ApplyLevelRange(spawnData, LevelMultiplierEx(spawnData, area.IsInDungeon, area.IsCage, area.IsEgg),
            average, range, false);
        float countMultiplier = CountMultiplierEx(spawnData, area.IsInDungeon, area.IsCage || area.IsEgg);

        int min = data.IsBoss(spawnData) ? _countClampBossMin : _countClampMin;
        int max = data.IsBoss(spawnData) ? _countClampBossMax : _countClampMax;
        int firstMin = data.IsBoss(spawnData) ? _countClampFirstBossMin : _countClampFirstMin;
        int firstMax = data.IsBoss(spawnData) ? _countClampFirstBossMax : _countClampFirstMax;

        if (spawnIndex == 0) {
            firstAverage = average;
            spawnData.MinCount =
                Math.Clamp(Convert.ToInt32(spawnData.MinCount * countMultiplier), firstMin, firstMax);
            spawnData.MaxCount =
                Math.Clamp(Convert.ToInt32(spawnData.MaxCount * countMultiplier), firstMin, firstMax);
        } else {
            spawnData.MinCount =
                Math.Clamp(Convert.ToInt32(spawnData.MinCount * countMultiplier), min, max);
            spawnData.MaxCount =
                Math.Clamp(Convert.ToInt32(spawnData.MaxCount * countMultiplier), min, max);
        }

        changes += (spawnData.MinLevel != originalMin ? 1 : 0)
            + (spawnData.MaxLevel != originalMax ? 1 : 0)
            + (spawnData.MinCount != originalCountMin ? 1 : 0)
            + (spawnData.MaxCount != originalCountMax ? 1 : 0);
    }

    /// <summary>
    /// With <c>outputLog</c> set, appends the simple name of <paramref name="area"/>, each of its entries and an
    /// empty line to the output log, and adds the species count of each entry to the total species count. With
    /// <paramref name="saveData"/> set, marks <paramref name="area"/> as modified.
    /// </summary>
    private void WriteAreaAsset(AreaData area, bool saveData = true) {
        if (outputLog) {
            _outputLogBuilder.AppendLine(area.SimpleName);
            area.SpawnEntries.ForEach(entry => {
                Print(entry, _outputLogBuilder);
                _totalSpeciesCount += entry.SpawnList.Count;
            });
            _outputLogBuilder.AppendLine();
        }

        if (saveData) {
            area.Modified = true;
        }
    }

    /// <summary>
    /// Puts each area of the run into one of nine lists: cages, eggs, boss eggs, the other boss areas through
    /// <see cref="AddBossArea"/>, and the other areas by whether they are in a dungeon. Then equalizes the rarity in
    /// each list with <see cref="EqualizeSpawns"/>, in the order field, dungeon, field boss, dungeon boss, night only
    /// field boss, night only dungeon boss, cage, egg and boss egg.
    /// </summary>
    private void EqualizeAreas() {
        List<AreaData> fieldList = [];
        List<AreaData> dungeonList = [];
        List<AreaData> fieldBossList = [];
        List<AreaData> dungeonBossList = [];
        List<AreaData> fieldBossNoctSplitList = [];
        List<AreaData> dungeonBossNoctSplitList = [];
        List<AreaData> cageList = [];
        List<AreaData> eggList = [];
        List<AreaData> eggBossList = [];

        foreach (AreaData area in _subList) {
            if (area.IsCage) {
                cageList.Add(area);
            } else if (area.IsEgg) {
                if (area.IsBoss) {
                    eggBossList.Add(area);
                } else {
                    eggList.Add(area);
                }
            } else if (area.IsBoss) {
                AddBossArea(area, fieldBossList, dungeonBossList, fieldBossNoctSplitList, dungeonBossNoctSplitList);
            } else {
                if (area.IsInDungeon) {
                    dungeonList.Add(area);
                } else {
                    fieldList.Add(area);
                }
            }
        }

        EqualizeSpawns(fieldList);
        EqualizeSpawns(dungeonList);
        EqualizeSpawns(fieldBossList);
        EqualizeSpawns(dungeonBossList);
        EqualizeSpawns(fieldBossNoctSplitList);
        EqualizeSpawns(dungeonBossNoctSplitList);
        EqualizeSpawns(cageList);
        EqualizeSpawns(eggList);
        EqualizeSpawns(eggBossList);
    }

    /// <summary>
    /// Adds <paramref name="area"/> to <paramref name="dungeonBossNoctSplitList"/> or
    /// <paramref name="fieldBossNoctSplitList"/> when <see cref="NightOnly"/> of the area is true, else to
    /// <paramref name="dungeonBossList"/> or <paramref name="fieldBossList"/>. The dungeon list gets the area when it
    /// is in a dungeon.
    /// </summary>
    private void AddBossArea(AreaData area, List<AreaData> fieldBossList, List<AreaData> dungeonBossList,
        List<AreaData> fieldBossNoctSplitList, List<AreaData> dungeonBossNoctSplitList) {
        // Fix Bosses Everywhere mixing together lists with nocturnal separation and ones without
        if (NightOnly(area)) {
            if (area.IsInDungeon) {
                dungeonBossNoctSplitList.Add(area);
            } else {
                fieldBossNoctSplitList.Add(area);
            }
        } else {
            if (area.IsInDungeon) {
                dungeonBossList.Add(area);
            } else {
                fieldBossList.Add(area);
            }
        }
    }

    /// <summary>
    /// Equalizes the rarity of the areas of <paramref name="editList"/>. Returns at once when the list is empty. Puts
    /// the entries of all its areas into a day list and a night list by their night only flag, and for each of the
    /// two counts the species of each rarity from 0 to 20, the rarity sum, the species and the entries. Returns when
    /// no area has more than one entry. Otherwise computes for day and night the average rarity, the share of each
    /// rarity among the species and the average species count per entry, and the ratio of night to day entries, 1
    /// when there are no day entries, and hands them to <see cref="DistributeEqualized"/>.
    /// </summary>
    private void EqualizeSpawns(List<AreaData> editList) {
        if (editList.Count == 0) {
            return;
        }

        List<SpawnEntry> diurnalSpawns = [];
        List<SpawnEntry> nocturnalSpawns = [];
        long[] rarityCountsDay = new long[21];
        long[] rarityCountsNight = new long[21];
        long raritySumDay = 0;
        long raritySumNight = 0;
        long rarityCountDay = 0;
        long rarityCountNight = 0;
        long groupCountDay = 0;
        long groupCountNight = 0;
        int maxEntries = 0;

        foreach (AreaData area in editList) {
            maxEntries = Math.Max(maxEntries, area.SpawnEntries.Count);

            foreach (SpawnEntry spawnEntry in area.SpawnEntries) {
                long raritySum = spawnEntry.SpawnList.Sum(x => (long) Rarity(x));

                if (spawnEntry.NightOnly) {
                    nocturnalSpawns.Add(spawnEntry);
                    raritySumNight += raritySum;
                    rarityCountNight += spawnEntry.SpawnList.Count;
                    spawnEntry.SpawnList.ForEach(x => ++rarityCountsNight[Rarity(x)]);
                    ++groupCountNight;
                } else {
                    diurnalSpawns.Add(spawnEntry);
                    raritySumDay += raritySum;
                    rarityCountDay += spawnEntry.SpawnList.Count;
                    spawnEntry.SpawnList.ForEach(x => ++rarityCountsDay[Rarity(x)]);
                    ++groupCountDay;
                }
            }
        }

        if (maxEntries < 2) {
            return;
        }

        double rarityAverageDay = (double) raritySumDay / rarityCountDay;
        double rarityAverageNight = (double) raritySumNight / rarityCountNight;
        double[] rarityAveragesDay = new double[21];
        double[] rarityAveragesNight = new double[21];

        for (int i = 0; i < 21; ++i) {
            rarityAveragesDay[i] = (double)rarityCountsDay[i] / rarityCountDay;
            rarityAveragesNight[i] = (double)rarityCountsNight[i] / rarityCountNight;
        }

        double groupSizeDay = (double) rarityCountDay / groupCountDay;
        double groupSizeNight = (double) rarityCountNight / groupCountNight;
        double nightRatio = diurnalSpawns.Count == 0 ? 1 : (double) nocturnalSpawns.Count / diurnalSpawns.Count;
        DistributeEqualized(editList, diurnalSpawns, nocturnalSpawns, rarityAverageDay, rarityAverageNight,
            rarityAveragesDay, rarityAveragesNight, groupSizeDay, groupSizeNight, nightRatio);
    }

    /// <summary>
    /// Reorders <paramref name="diurnalSpawns"/> and <paramref name="nocturnalSpawns"/> with
    /// <see cref="DuplicatesSplitShuffle"/>, day first, and takes the night entry count of each area of
    /// <paramref name="editList"/> from <see cref="NightCounts"/>. The rest of an area's entry count is its day
    /// count. For each area in turn, takes day and night entries with <see cref="FitToRarityCounts"/>. Then, for each
    /// area in turn, fills both lists up to their counts with <see cref="FitToRarityAverage"/> and sets the day
    /// entries followed by the night entries as the area's entries.
    /// </summary>
    private void DistributeEqualized(List<AreaData> editList, List<SpawnEntry> diurnalSpawns,
        List<SpawnEntry> nocturnalSpawns, double rarityAverageDay, double rarityAverageNight,
        double[] rarityAveragesDay, double[] rarityAveragesNight, double groupSizeDay, double groupSizeNight,
        double nightRatio) {
        diurnalSpawns = DuplicatesSplitShuffle(diurnalSpawns);
        nocturnalSpawns = DuplicatesSplitShuffle(nocturnalSpawns);

        List<List<SpawnEntry>> spawnListsDay = [];
        List<List<SpawnEntry>> spawnListsNight = [];
        List<int> nightCounts = NightCounts(editList, nightRatio, nocturnalSpawns);

        for (int i = 0; i < editList.Count; ++i) {
            AreaData area = editList[i];
            int countNight = nightCounts[i];
            int countDay = area.SpawnEntries.Count - countNight;
            spawnListsDay.Add(FitToRarityCounts(diurnalSpawns, countDay, rarityAveragesDay, groupSizeDay));
            spawnListsNight.Add(FitToRarityCounts(nocturnalSpawns, countNight, rarityAveragesNight,
                groupSizeNight));
        }

        for (int i = 0; i < editList.Count; ++i) {
            AreaData area = editList[i];
            int countNight = nightCounts[i];
            int countDay = area.SpawnEntries.Count - countNight;
            area.SpawnEntries = [
                .. FitToRarityAverage(spawnListsDay[i], diurnalSpawns, countDay, rarityAverageDay),
                .. FitToRarityAverage(spawnListsNight[i], nocturnalSpawns, countNight, rarityAverageNight)];
        }
    }

    /// <summary>
    /// Returns the entries of <paramref name="spawns"/> in a new order. The local <c>UniqueKey</c> of an entry is the
    /// names of its boss species, or of all its species when it has no boss, sorted and joined with commas. The
    /// first entry with a key goes into a first list, the second into a second list, and so on. Each key, in the
    /// order its dictionary lists them, gets the next place from one shuffle with the run's random source. Each list
    /// is sorted by those places, and the lists follow each other in the result.
    /// </summary>
    private List<SpawnEntry> DuplicatesSplitShuffle(List<SpawnEntry> spawns) {
        Dictionary<string, int> uniqueGroupCounts = [];
        List<List<SpawnEntry>> duplicateLists = [];

        foreach (SpawnEntry spawnEntry in spawns) {
            string key = UniqueKey(spawnEntry);
            int count = 1;

            if (!uniqueGroupCounts.TryAdd(key, 1)) {
                count = ++uniqueGroupCounts[key];
            }

            while (duplicateLists.Count < count) {
                duplicateLists.Add([]);
            }

            duplicateLists[count - 1].Add(spawnEntry);
        }

        int[] indices = [.. Enumerable.Range(0, uniqueGroupCounts.Count)];
        _random.Shuffle(indices);
        int groupIndex = 0;

        foreach (KeyValuePair<string, int> keyPair in uniqueGroupCounts) {
            uniqueGroupCounts[keyPair.Key] = indices[groupIndex++];
        }

        foreach (List<SpawnEntry> spawnList in duplicateLists) {
            spawnList.Sort((x, y) => uniqueGroupCounts[UniqueKey(x)] - uniqueGroupCounts[UniqueKey(y)]);
        }

        return [.. duplicateLists.SelectMany(x => x)];
        string UniqueKey(SpawnEntry spawnEntry) {
            List<SpawnData> spawnList = spawnEntry.SpawnList;

            if (spawnList.Exists(data.IsBoss)) {
                spawnList = spawnList.FindAll(data.IsBoss);
            }

            string[] names = [.. spawnList.ConvertAll(x => x.Name)];
            Array.Sort(names, string.Compare);
            return string.Join(",", names);
        }
    }

    /// <summary>
    /// Returns the night entry count of each area of <paramref name="editList"/>: its entry count times
    /// <paramref name="nightRatio"/>, rounded to the nearest whole number, a half to the even one. While the sum of
    /// the counts is below the count of <paramref name="nocturnalSpawns"/>, it shuffles the areas with the run's
    /// random source and adds one to each area in that order whose count is below its entry count, until the sums
    /// match. While the sum is above, it does the same and takes one from each area whose count is above 0.
    /// </summary>
    private List<int> NightCounts(List<AreaData> editList, double nightRatio, List<SpawnEntry> nocturnalSpawns) {
        List<int> nightCounts = [];
        int nightSum = 0;

        foreach (AreaData area in editList) {
            int countNight = Convert.ToInt32(area.SpawnEntries.Count * nightRatio);
            nightSum += countNight;
            nightCounts.Add(countNight);
        }

        while (nightSum < nocturnalSpawns.Count) {
            int[] indices = [.. Enumerable.Range(0, nightCounts.Count)];
            _random.Shuffle(indices);

            for (int i = 0; i < indices.Length && nightSum < nocturnalSpawns.Count; ++i) {
                if (nightCounts[indices[i]] < editList[indices[i]].SpawnEntries.Count) {
                    ++nightCounts[indices[i]];
                    ++nightSum;
                }
            }
        }

        while (nightSum > nocturnalSpawns.Count) {
            int[] indices = [.. Enumerable.Range(0, nightCounts.Count)];
            _random.Shuffle(indices);

            for (int i = 0; i < indices.Length && nightSum > nocturnalSpawns.Count; ++i) {
                if (nightCounts[indices[i]] > 0) {
                    --nightCounts[indices[i]];
                    --nightSum;
                }
            }
        }

        return nightCounts;
    }

    /// <summary>
    /// Returns an empty list when <paramref name="count"/> is 0. Otherwise goes through <paramref name="spawns"/> in
    /// order and moves an entry into the returned list when no species of it has a rarity whose count among the
    /// species moved so far has reached its share in <paramref name="rarityAverages"/> times
    /// <paramref name="groupSize"/> times <paramref name="count"/>. Stops when the list holds
    /// <paramref name="count"/> entries.
    /// </summary>
    private List<SpawnEntry> FitToRarityCounts(List<SpawnEntry> spawns, int count, double[] rarityAverages,
        double groupSize) {
        if (count == 0) {
            return [];
        }

        List<SpawnEntry> spawnList = [];
        long[] rarityCounts = new long[21];

        for (int i = 0; i < spawns.Count;) {
            if (!spawns[i].SpawnList.Exists(spawnData => {
                int rarity = Rarity(spawnData);
                return rarityCounts[rarity] >= rarityAverages[rarity] * groupSize * count;
            })) {
                foreach (SpawnData spawnData in spawns[i].SpawnList) {
                    ++rarityCounts[Rarity(spawnData)];
                }

                spawnList.Add(spawns[i]);
                spawns.RemoveAt(i);

                if (spawnList.Count >= count) {
                    break;
                }
            } else {
                ++i;
            }
        }

        return spawnList;
    }

    /// <summary>
    /// Moves entries from <paramref name="spawns"/> into <paramref name="spawnList"/> until it holds
    /// <paramref name="count"/> entries, and returns it. Each step takes the first entry that gives the list's
    /// species the highest average rarity not above <paramref name="rarityAverage"/>, or, when every entry gives
    /// more, the first entry that gives the lowest average.
    /// </summary>
    private List<SpawnEntry> FitToRarityAverage(List<SpawnEntry> spawnList, List<SpawnEntry> spawns,
        int count, double rarityAverage) {
        long raritySum = 0;
        long rarityCount = 0;

        foreach (SpawnEntry spawnEntry in spawnList) {
            raritySum += spawnEntry.SpawnList.Sum(x => (long)Rarity(x));
            rarityCount += spawnEntry.SpawnList.Count;
        }

        while (spawnList.Count < count) {
            int minIndex = -1;
            int maxIndex = -1;
            double minValue = double.MaxValue;
            double maxValue = double.MinValue;

            for (int i = 0; i < spawns.Count; ++i) {
                SpawnEntry spawnEntry = spawns[i];
                double average = (double) (raritySum + spawnEntry.SpawnList.Sum(x => (long) Rarity(x)))
                    / (rarityCount + spawnEntry.SpawnList.Count);

                if (average < minValue) {
                    minValue = average;
                    minIndex = i;
                }

                if (average <= rarityAverage && average > maxValue) {
                    maxValue = average;
                    maxIndex = i;
                }
            }

            int addIndex = maxIndex != -1 ? maxIndex : minIndex;
            spawnList.Add(spawns[addIndex]);
            raritySum += spawns[addIndex].SpawnList.Sum(x => (long)Rarity(x));
            rarityCount += spawns[addIndex].SpawnList.Count;
            spawns.RemoveAt(addIndex);
        }

        return spawnList;
    }

    /// <summary>
    /// For each area of the run, generates the levels of each of its entries with <see cref="GenerateLevels"/> and
    /// the level multiplier of the area's kind, then finishes the area with <see cref="PostProcessArea"/>, passing the
    /// sum of its entry weights and <see cref="NightOnly"/> of the area.
    /// </summary>
    private void FinishEqualizedAreas() {
        foreach (AreaData area in _subList) {
            foreach (SpawnEntry spawnEntry in area.SpawnEntries) {
                GenerateLevels(spawnEntry, area,
                    x => LevelMultiplierEx(x, area.IsInDungeon, area.IsCage, area.IsEgg));
            }

            PostProcessArea(area, area.SpawnEntries.Sum(x => (long)x.Weight), NightOnly(area));
        }
    }

    /// <summary>
    /// Finishes the entries of <paramref name="area"/>. With the form's custom weights and its adjust probability
    /// option, turns the weights into percentages with <see cref="AdjustProbabilities"/>. With the form's vanilla
    /// plus option, for an area that is no added boss area or whose bosses everywhere chance is 1, puts the vanilla
    /// entries in front with <see cref="InsertVanillaSpawns"/>. Then fixes an overflow of
    /// <paramref name="weightSum"/> with <see cref="IntOverflowFix"/>, sorts the generated entries with
    /// <see cref="SortGeneratedEntries"/>, and with the form's vanilla merge option, outside cages and eggs, merges
    /// vanilla groups into them with <see cref="MergeVanillaSpawns"/>. Last, writes the area with
    /// <see cref="WriteAreaAsset"/>, except an added boss area and, outside the form's no randomization method, an
    /// area with bosses everywhere that is no boss area and no cage.
    /// </summary>
    private void PostProcessArea(AreaData area, long weightSum, bool nightOnly) {
        List<SpawnEntry> spawnEntries = area.SpawnEntries;

        // Convert To Percentage
        if (settings.Bool(SettingNames.WeightTypeCustom) && settings.Bool(SettingNames.WeightAdjustProbability)) {
            AdjustProbabilities(spawnEntries, ref weightSum);
        }
        // Add To Vanilla
        List<SpawnEntry> vanillaSpawns = [];

        if (settings.Bool(SettingNames.VanillaPlus) && (!area.Filename.StartsWith('~')
            || BossesEverywhereChance(area) == 1)) {
            vanillaSpawns = InsertVanillaSpawns(area, spawnEntries, ref weightSum, ref nightOnly);
        }

        IntOverflowFix(spawnEntries, weightSum, nightOnly);
        SortGeneratedEntries(spawnEntries, vanillaSpawns);

        if (settings.Bool(SettingNames.VanillaMerge) && !area.IsCage && !area.IsEgg) {
            MergeVanillaSpawns(area, spawnEntries, vanillaSpawns);
        }

        if (!area.Filename.StartsWith('~')
            && (settings.Bool(SettingNames.MethodNone) || !BossesEverywhere(area) || area.IsBoss || area.IsCage)) {
            WriteAreaAsset(area);
        }
    }

    /// <summary>
    /// Splits <paramref name="spawnEntries"/> into a day and a night list and sorts each by weight, ascending.
    /// With more than one entry, scales each list into percentage tiers with <see cref="WeightsToPercents"/>. The
    /// day total is 300 per entry and at least 100. The night total is that times the form's night-only weight, or
    /// the same total with the form's vanilla plus option. Then stores the new sum of all weights in
    /// <paramref name="weightSum"/>.
    /// </summary>
    private void AdjustProbabilities(List<SpawnEntry> spawnEntries, ref long weightSum) {
        List<SpawnEntry> diurnalEntries = [];
        List<SpawnEntry> nocturnalEntries = [];

        foreach (SpawnEntry spawnEntry in spawnEntries) {
            if (spawnEntry.NightOnly) {
                nocturnalEntries.Add(spawnEntry);
            } else {
                diurnalEntries.Add(spawnEntry);
            }
        }

        diurnalEntries.Sort((x, y) => x.Weight - y.Weight);
        nocturnalEntries.Sort((x, y) => x.Weight - y.Weight);

        if (spawnEntries.Count > 1) {
            long totalSum = Math.Max(300L * spawnEntries.Count, 100);
            WeightsToPercents(diurnalEntries, totalSum);
            WeightsToPercents(nocturnalEntries,
                Convert.ToInt32(totalSum * (settings.Bool(SettingNames.VanillaPlus) ? 1.0 : _weightNightOnly)));
            weightSum = spawnEntries.Sum(x => (long)x.Weight);
        }
    }

    /// <summary>
    /// Splits <paramref name="entries"/>, sorted by weight, into tiers at the minimum weights 5, 10, 16 and 31,
    /// and scales the tiers to 1, 5, 10 and 25 percent of <paramref name="totalSum"/> and the rest to 59 percent.
    /// A tier is skipped when the whole list has no weight below its minimum or none at or above it, and its percentage
    /// goes to the last tier. A tier is also skipped when the tiers before it took every weight below its minimum, and
    /// its percentage is lost. When the largest weight is under 59, the last tier gets that weight as its percentage
    /// instead, and the total is first multiplied by 100 over 100 less the percentages of the tiers skipped on the
    /// whole list, less 59, plus that weight. Each weight stays at least 1. Does nothing for an empty list.
    /// </summary>
    private void WeightsToPercents(List<SpawnEntry> entries, long totalSum) {
        if (entries.Count == 0) {
            return;
        }

        int[] breakpoints = [ 1, 5, 10, 25, 59 ];
        int[] minWeights = [ 5, 10, 16, 31, int.MaxValue ];
        int skippedPercent = 0;

        for (int i = 0; i < breakpoints.Length - 1; ++i) {
            int endIndex = entries.FindIndex(x => x.Weight >= minWeights[i]);

            if (endIndex is -1 or 0) {
                skippedPercent += breakpoints[i];
            }
        }

        if (entries[^1].Weight < breakpoints[^1]) {
            totalSum = Convert.ToInt32(totalSum * 100.0
                / (100 - skippedPercent - breakpoints[^1] + entries[^1].Weight));
        }

        for (int i = 0; i < breakpoints.Length; ++i) {
            int percent = breakpoints[i];
            int endIndex = entries.FindIndex(x => x.Weight >= minWeights[i]);

            if (endIndex is -1 or 0) {
                if (i == breakpoints.Length - 1) {
                    endIndex = entries.Count;
                } else {
                    continue;
                }
            }

            if (i == breakpoints.Length - 1) {
                if (entries[^1].Weight < breakpoints[^1]) {
                    percent = entries[^1].Weight;
                } else {
                    percent += skippedPercent;
                }
            }

            List<SpawnEntry> adjustedEntries = entries[..endIndex];
            entries = entries[endIndex..];
            double scale = percent / 100.0 * totalSum / adjustedEntries.Sum(x => (long) x.Weight);
            adjustedEntries.ForEach(x => x.Weight = Math.Max(1, Convert.ToInt32(x.Weight * scale)));
        }
    }

    /// <summary>
    /// Clones the vanilla entries of <paramref name="area"/>, or of its base area for an added boss area, and
    /// filters them with <see cref="FilterVanillaSpawns"/> under the form's vanilla plus filter option. Scales
    /// the weights with <see cref="ScaleAroundVanilla"/> and puts the vanilla entries in front of
    /// <paramref name="spawnEntries"/>. When that fitted only the day entries, fits the night entries with
    /// <see cref="SelectiveScale"/> to the form's vanilla plus chance of all weights. Stores the new sum of all
    /// weights in <paramref name="weightSum"/> and sets <paramref name="nightOnly"/> to false.
    /// </summary>
    /// <returns>The vanilla entries that now stand in front.</returns>
    private List<SpawnEntry> InsertVanillaSpawns(AreaData area, List<SpawnEntry> spawnEntries, ref long weightSum,
        ref bool nightOnly) {
        List<SpawnEntry> vanillaSpawns = data.AreaData[area.Filename.StartsWith('~')
            ? area.Filename[1..]
            : $"{(area.IsCage ? "Cage:" : "")}{area.Filename}"]
            .SpawnEntries.ConvertAll(entry => entry.Clone());

        if (settings.Bool(SettingNames.VanillaPlusFilter)) {
            FilterVanillaSpawns(vanillaSpawns, area);
        }

        long vanillaWeightSum = vanillaSpawns.Sum(x => (long) x.Weight);
        long vanillaNightSum = vanillaSpawns.FindAll(x => x.NightOnly).Sum(x => (long) x.Weight);
        List<SpawnEntry> nightSpawns = spawnEntries.FindAll(x => x.NightOnly);
        long nightSum = nightSpawns.Sum(x => (long) x.Weight);
        bool rescaleNight = ScaleAroundVanilla(spawnEntries, vanillaSpawns, nightSpawns, ref weightSum,
            vanillaWeightSum, vanillaNightSum, nightSum);

        spawnEntries.InsertRange(0, vanillaSpawns);

        if (rescaleNight) {
            List<SpawnEntry> newDaySpawns = spawnEntries.FindAll(x => !x.NightOnly);
            List<SpawnEntry> newNightSpawns = spawnEntries.FindAll(x => x.NightOnly);
            SelectiveScale(newNightSpawns.Sum(x => (long)x.Weight), newDaySpawns.Sum(x => (long)x.Weight),
                newDaySpawns, newNightSpawns, _vanillaPlusChance);
        }

        weightSum = spawnEntries.Sum(x => (long)x.Weight);
        nightOnly = false;
        return vanillaSpawns;
    }

    /// <summary>
    /// Scales weights with <see cref="SelectiveScale"/> so that <paramref name="spawnEntries"/> make up the
    /// form's vanilla plus chance against <paramref name="vanillaSpawns"/>. When both lists have night entries and
    /// neither is all night, this goes through <see cref="MatchVanillaNightRatio"/>. When both have night entries
    /// and one is all night, it counts only the vanilla night weights. When only the generated entries have night
    /// entries, it fits only their day entries against the vanilla entries, so either the vanilla weights or those day
    /// weights are multiplied. When only the vanilla entries have night entries and are not all night, it counts only
    /// the vanilla day weights.
    /// </summary>
    /// <returns>True when only the day entries were fitted and the night entries still need it.</returns>
    private bool ScaleAroundVanilla(List<SpawnEntry> spawnEntries, List<SpawnEntry> vanillaSpawns,
        List<SpawnEntry> nightSpawns, ref long weightSum, long vanillaWeightSum, long vanillaNightSum,
        long nightSum) {
        bool rescaleNight = false;

        if (nightSpawns.Count != 0) {
            if (vanillaNightSum != 0) {
                if (nightSum != weightSum && vanillaNightSum != vanillaWeightSum) {
                    MatchVanillaNightRatio(spawnEntries, vanillaSpawns, nightSpawns, ref weightSum, vanillaWeightSum,
                        vanillaNightSum, nightSum);
                } else {
                    SelectiveScale(weightSum, vanillaNightSum, vanillaSpawns, spawnEntries, _vanillaPlusChance);
                }
            } else {
                SelectiveScale(weightSum - nightSum, vanillaWeightSum, vanillaSpawns,
                    spawnEntries.FindAll(x => !x.NightOnly), _vanillaPlusChance);
                rescaleNight = true;
            }
        } else {
            if (vanillaNightSum != 0 && vanillaNightSum != vanillaWeightSum) {
                SelectiveScale(weightSum, vanillaWeightSum - vanillaNightSum, vanillaSpawns,
                    spawnEntries, _vanillaPlusChance);
            } else {
                SelectiveScale(weightSum, vanillaWeightSum, vanillaSpawns, spawnEntries, _vanillaPlusChance);
            }
        }

        return rescaleNight;
    }

    /// <summary>
    /// Multiplies the weights of <paramref name="nightSpawns"/> up, or the day weights of
    /// <paramref name="spawnEntries"/> up, so that the night to day ratio of <paramref name="spawnEntries"/>
    /// matches that of the vanilla weights. Stores the new sum of all weights in <paramref name="weightSum"/>, then
    /// scales with <see cref="SelectiveScale"/> so that <paramref name="spawnEntries"/> make up the form's
    /// vanilla plus chance against <paramref name="vanillaSpawns"/>.
    /// </summary>
    private void MatchVanillaNightRatio(List<SpawnEntry> spawnEntries, List<SpawnEntry> vanillaSpawns,
        List<SpawnEntry> nightSpawns, ref long weightSum, long vanillaWeightSum, long vanillaNightSum,
        long nightSum) {
        double nightRatio = (double) vanillaNightSum / (vanillaWeightSum - vanillaNightSum);
        double nightScale = nightRatio / ((double) nightSum / (weightSum - nightSum));

        if (nightScale >= 1) {
            MultiplyWeights(nightSpawns, nightScale);
        } else {
            MultiplyWeights(spawnEntries.FindAll(x => !x.NightOnly), 1 / nightScale);
        }

        weightSum = spawnEntries.Sum(x => (long)x.Weight);
        SelectiveScale(weightSum, vanillaWeightSum, vanillaSpawns, spawnEntries,
            _vanillaPlusChance);
    }

    /// <summary>
    /// Sorts the entries of <paramref name="spawnEntries"/> that follow the count of
    /// <paramref name="vanillaSpawns"/>, by their first species: day before night, then by weight, descending,
    /// pals before others, for pals a <c>BOSS_</c> name first, then by paldeck number with negative numbers last,
    /// then by paldeck suffix, and last by name.
    /// </summary>
    private void SortGeneratedEntries(List<SpawnEntry> spawnEntries, List<SpawnEntry> vanillaSpawns) =>
        CollectionsMarshal.AsSpan(spawnEntries)[vanillaSpawns.Count..].Sort((x, y) => {
            if (x.NightOnly != y.NightOnly) {
                return (x.NightOnly ? 1 : 0) - (y.NightOnly ? 1 : 0);
            }

            if (x.Weight != y.Weight) {
                return y.Weight - x.Weight;
            }

            if (data.IsPal(x.SpawnList[0]) != data.IsPal(y.SpawnList[0])) {
                return (data.IsPal(y.SpawnList[0]) ? 1 : 0) - (data.IsPal(x.SpawnList[0]) ? 1 : 0);
            }

            if (data.IsPal(x.SpawnList[0])) {
                bool bossX = x.SpawnList[0].Name.StartsWith(NameAffixes.BossPrefix, StringComparison.OrdinalIgnoreCase);
                bool bossY = y.SpawnList[0].Name.StartsWith(NameAffixes.BossPrefix, StringComparison.OrdinalIgnoreCase);

                if (bossX != bossY) {
                    return (bossY ? 1 : 0) - (bossX ? 1 : 0);
                }

                string baseNameX = x.SpawnList[0].BaseName;
                string baseNameY = y.SpawnList[0].BaseName;

                if (data.PalData[baseNameX].ZukanIndex != data.PalData[baseNameY].ZukanIndex) {
                    bool negativeX = data.PalData[baseNameX].ZukanIndex < 0;
                    bool negativeY = data.PalData[baseNameY].ZukanIndex < 0;

                    if (negativeX != negativeY) {
                        return (negativeX ? 1 : 0) - (negativeY ? 1 : 0);
                    }

                    return data.PalData[baseNameX].ZukanIndex - data.PalData[baseNameY].ZukanIndex;
                }

                if (data.PalData[baseNameX].ZukanIndexSuffix != data.PalData[baseNameY].ZukanIndexSuffix) {
                    return string.Compare(data.PalData[baseNameX].ZukanIndexSuffix,
                        data.PalData[baseNameY].ZukanIndexSuffix);
                }
            }

            return string.Compare(x.SpawnList[0].Name, y.SpawnList[0].Name);
        });

    /// <summary>
    /// Clones the vanilla entries of <paramref name="area"/>, or of its base area for an added boss area, and
    /// filters them with <see cref="FilterVanillaSpawns"/> under the form's vanilla merge filter option. Then
    /// merges their day entries into the day entries of <paramref name="spawnEntries"/> that follow the count of
    /// <paramref name="vanillaSpawns"/>, and the night entries likewise, with <see cref="MergeGroups"/>.
    /// Vanilla entries with weight 0 are left out.
    /// </summary>
    private void MergeVanillaSpawns(AreaData area, List<SpawnEntry> spawnEntries, List<SpawnEntry> vanillaSpawns) {
        List<SpawnEntry> mergedVanillaSpawns =
            data.AreaData[area.Filename.StartsWith('~') ? area.Filename[1..] : area.Filename]
            .SpawnEntries.ConvertAll(x => x.Clone());

        if (settings.Bool(SettingNames.VanillaMergeFilter)) {
            FilterVanillaSpawns(mergedVanillaSpawns, area);
        }

        List<SpawnEntry> vanillaSpawnsDay = mergedVanillaSpawns.FindAll(x => !x.NightOnly && x.Weight != 0);
        List<SpawnEntry> vanillaSpawnsNight = mergedVanillaSpawns.FindAll(x => x.NightOnly && x.Weight != 0);
        List<SpawnEntry> spawnsDay = spawnEntries[vanillaSpawns.Count..].FindAll(x => !x.NightOnly);
        List<SpawnEntry> spawnsNight = spawnEntries[vanillaSpawns.Count..].FindAll(x => x.NightOnly);
        MergeGroups(vanillaSpawnsDay, spawnsDay);
        MergeGroups(vanillaSpawnsNight, spawnsNight);
    }

    /// <summary>
    /// Shuffles each run of equal weights in <paramref name="newSpawns"/> and sorts
    /// <paramref name="vanSpawns"/> by weight, descending, keeping the order of equal weights. Then puts clones of
    /// the species of a vanilla entry in front of the species of each new entry, in order. It moves on to the next
    /// vanilla entry once the new weights so far reach the share of all new weights that the vanilla weights so far
    /// have of all vanilla weights. Does nothing when either list is empty.
    /// </summary>
    private void MergeGroups(List<SpawnEntry> vanSpawns, List<SpawnEntry> newSpawns) {
        if (vanSpawns.Count == 0 || newSpawns.Count == 0) {
            return;
        }

        int currentWeight = newSpawns[0].Weight;
        int lastIndex = 0;

        for (int i = 0; i < newSpawns.Count; ++i) {
            if (newSpawns[i].Weight != currentWeight) {
                _random.Shuffle(CollectionsMarshal.AsSpan(newSpawns)[lastIndex..i]);
                currentWeight = newSpawns[i].Weight;
                lastIndex = i;
            }
        }

        _random.Shuffle(CollectionsMarshal.AsSpan(newSpawns)[lastIndex..]);
        // The simplest way to do a stable sort?
        MemoryExtensions.Sort([.. vanSpawns.Select((x, i) => new KeyValuePair<SpawnEntry, int>(x, i))],
            CollectionsMarshal.AsSpan(vanSpawns), (x, y) => {
                if (x.Key.Weight != y.Key.Weight) {
                    return y.Key.Weight - x.Key.Weight;
                }

                return x.Value - y.Value;
            });
        int vanSum = vanSpawns.Sum(x => x.Weight);
        int newSum = newSpawns.Sum(x => x.Weight);
        int vanCount = vanSpawns[0].Weight;
        int newCount = 0;
        int index = 0;

        foreach (SpawnEntry entry in newSpawns) {
            entry.SpawnList.InsertRange(0, vanSpawns[index].SpawnList.ConvertAll(x => x.Clone()));
            newCount += entry.Weight;

            if (index + 1 < vanSpawns.Count
                && newCount >= Convert.ToInt32((double)vanCount / vanSum * newSum)) {
                ++index;
                vanCount += vanSpawns[index].Weight;
            }
        }
    }

    /// <summary>
    /// Multiplies weights so that the weights of <paramref name="fittedSpawns"/>, which sum to
    /// <paramref name="fittedSum"/>, make up <paramref name="percentageToFit"/> of the total of both lists, against
    /// <paramref name="oppositeFittedSpawns"/>, which sum to <paramref name="oppositeFittedSum"/>. Only scales up:
    /// the weights of <paramref name="oppositeFittedSpawns"/> when their scale is at least 1, else those of
    /// <paramref name="fittedSpawns"/> by the inverse, which keeps the rounding error small.
    /// </summary>
    private void SelectiveScale(long fittedSum, long oppositeFittedSum, List<SpawnEntry> oppositeFittedSpawns,
        List<SpawnEntry> fittedSpawns, double percentageToFit) {
        double oppositeFittedScale = fittedSum * (1 - percentageToFit) / (oppositeFittedSum * percentageToFit);

        if (oppositeFittedScale >= 1) {
            MultiplyWeights(oppositeFittedSpawns, oppositeFittedScale);
        } else {
            MultiplyWeights(fittedSpawns, 1 / oppositeFittedScale);
        }
    }

    /// <summary>
    /// Multiplies the weight of each entry of <paramref name="entries"/> by <paramref name="scale"/>, rounded. A
    /// weight that does not fit an <c>int</c> becomes <see cref="int.MaxValue"/>.
    /// </summary>
    private void MultiplyWeights(List<SpawnEntry> entries, double scale) {
        foreach (SpawnEntry spawnEntry in entries) {
            try {
                spawnEntry.Weight = Convert.ToInt32(spawnEntry.Weight * scale);
            } catch (OverflowException) {
                spawnEntry.Weight = int.MaxValue;
            }
        }
    }

    /// <summary>
    /// When <paramref name="weightSum"/> is over <see cref="int.MaxValue"/>, scales the weights of
    /// <paramref name="spawnEntries"/> down to fit: all of them with <see cref="ScaleWeights"/> when the form's
    /// overflow fix mode is ScaleAll or <paramref name="nightOnly"/> is false, else with
    /// <see cref="ScaleDayAndNight"/>.
    /// </summary>
    private void IntOverflowFix(List<SpawnEntry> spawnEntries, long weightSum, bool nightOnly) {
        if (weightSum > int.MaxValue) {
            if (settings.Choice(SettingNames.OverflowFixMode) == "Scale All" || !nightOnly) {
                ScaleWeights(spawnEntries, weightSum, int.MaxValue);
            } else {
                ScaleDayAndNight(spawnEntries);
            }
        }
    }

    /// <summary>
    /// Scales the part above 1 of each weight of <paramref name="entries"/>, so that <paramref name="sum"/> less one
    /// per entry becomes <paramref name="maxValue"/> less one and a half per entry.
    /// </summary>
    private void ScaleWeights(List<SpawnEntry> entries, long sum, int maxValue) {
        double startSum = sum - entries.Count;
        double endSum = maxValue - entries.Count * 1.5;
        double scale = endSum / startSum;
        entries.ForEach(spawnEntry =>
            spawnEntry.Weight = Convert.ToInt32((spawnEntry.Weight - 1) * scale) + 1);
    }

    /// <summary>
    /// Scales the weights of <paramref name="spawnEntries"/> down by day and night. In the form's Dynamic overflow
    /// fix mode, when the smallest day weight is over 1, divides each day weight by it, at least 1. When the day and
    /// night weights still sum to more than <see cref="int.MaxValue"/>, scales with <see cref="ScaleWeights"/> only
    /// the night entries into the room the day weights leave, in the ScaleNightOnly mode with more than one and a
    /// half per night entry left, else all entries.
    /// </summary>
    private void ScaleDayAndNight(List<SpawnEntry> spawnEntries) {
        long diurnalSum = 0;
        long nocturnalSum = 0;
        int diurnalMin = int.MaxValue;
        List<SpawnEntry> diurnalEntries = [];
        List<SpawnEntry> nocturnalEntries = [];

        foreach (SpawnEntry spawnEntry in spawnEntries) {
            if (spawnEntry.NightOnly) {
                nocturnalSum += spawnEntry.Weight;
                nocturnalEntries.Add(spawnEntry);
            } else {
                diurnalSum += spawnEntry.Weight;
                diurnalMin = Math.Min(diurnalMin, spawnEntry.Weight);
                diurnalEntries.Add(spawnEntry);
            }
        }

        if (settings.Choice(SettingNames.OverflowFixMode) == "Dynamic (Multi-Pass)" && diurnalMin > 1) {
            diurnalSum = 0;

            foreach (SpawnEntry spawnEntry in diurnalEntries) {
                spawnEntry.Weight = Math.Max(1, Convert.ToInt32(spawnEntry.Weight / (double)diurnalMin));
                diurnalSum += spawnEntry.Weight;
            }
        }

        if (diurnalSum + nocturnalSum > int.MaxValue) {
            if (settings.Choice(SettingNames.OverflowFixMode) == "Scale Night-Only"
                && int.MaxValue - diurnalSum > nocturnalEntries.Count * 1.5) {
                ScaleWeights(nocturnalEntries, nocturnalSum, Convert.ToInt32(int.MaxValue - diurnalSum));
            } else {
                ScaleWeights(spawnEntries, nocturnalSum + diurnalSum, int.MaxValue);
            }
        }
    }

    /// <summary>
    /// Merges into <paramref name="area"/> the boss area of <see cref="_subList"/> whose file name is that of
    /// <paramref name="area"/> with a <c>~</c> in front, then writes the area with <see cref="WriteAreaAsset"/>. At a
    /// <see cref="BossesEverywhereChance"/> of 1 the area takes the boss area's entries. Otherwise the boss area's day
    /// entries are scaled with <see cref="SelectiveScale"/> to that chance against the area's day entries, or against
    /// all its entries with the form's vanilla plus option, and added. When the area has no day entries, they are
    /// scaled against a placeholder entry of weight 1, which is added with them. Without vanilla plus, when the area
    /// has night and day entries, its night entries are scaled against the day entries to the share that
    /// <see cref="_weightNightOnly"/> sets. The boss area's night entries are scaled to the chance against all the
    /// area's entries and added, and <see cref="IntOverflowFix"/> runs on the area's entries.
    /// </summary>
    private void MergeBossesEverywhere(AreaData area) {
        AreaData addedBosses = _subList.Find(x => x.Filename == $"~{area.Filename}")!;

        if (BossesEverywhereChance(area) == 1) {
            area.SpawnEntries = addedBosses.SpawnEntries;
        } else {
            List<SpawnEntry> diurnalSpawns = area.SpawnEntries.FindAll(x => !x.NightOnly);
            List<SpawnEntry> nocturnalSpawns = area.SpawnEntries.FindAll(x => x.NightOnly);
            List<SpawnEntry> addedDiurnalSpawns = addedBosses.SpawnEntries.FindAll(x => !x.NightOnly);
            List<SpawnEntry> addedNocturnalSpawns = addedBosses.SpawnEntries.FindAll(x => x.NightOnly);

            if (addedDiurnalSpawns.Count != 0) {
                if (diurnalSpawns.Count != 0) {
                    SelectiveScale(addedDiurnalSpawns.Sum(x => (long)x.Weight),
                        diurnalSpawns.Sum(x => (long)x.Weight),
                        settings.Bool(SettingNames.VanillaPlus) ? area.SpawnEntries : diurnalSpawns, addedDiurnalSpawns,
                        BossesEverywhereChance(area));
                } else {
                    List<SpawnEntry> nullSpawn =
                        [new() { Weight = 1, SpawnList = [new(UnrealNames.RowName) { MaxLevel = 1 }] }];
                    SelectiveScale(addedDiurnalSpawns.Sum(x => (long)x.Weight), 1, nullSpawn,
                        addedDiurnalSpawns, BossesEverywhereChance(area));
                    addedDiurnalSpawns.Add(nullSpawn[0]);
                }

                area.SpawnEntries.AddRange(addedDiurnalSpawns);
                diurnalSpawns.AddRange(addedDiurnalSpawns);
            }

            if (nocturnalSpawns.Count != 0 && diurnalSpawns.Count != 0 && !settings.Bool(SettingNames.VanillaPlus)) {
                SelectiveScale(nocturnalSpawns.Sum(x => (long)x.Weight), diurnalSpawns.Sum(x => (long)x.Weight),
                    diurnalSpawns, nocturnalSpawns, (double)_weightNightOnly / (_weightNightOnly + 1));
            }

            if (addedNocturnalSpawns.Count != 0) {
                SelectiveScale(addedNocturnalSpawns.Sum(x => (long)x.Weight),
                    area.SpawnEntries.Sum(x => (long)x.Weight),
                    area.SpawnEntries, addedNocturnalSpawns, BossesEverywhereChance(area));
                area.SpawnEntries.AddRange(addedNocturnalSpawns);
            }

            IntOverflowFix(area.SpawnEntries, area.SpawnEntries.Sum(x => (long)x.Weight), NightOnly(area));
        }

        WriteAreaAsset(area);
    }

    /// <summary>
    /// Gives each human boss area of <see cref="_areaList"/> new human names. The first species of its first entry
    /// gets a name from <see cref="RandomHumanBossName"/>. In a squad, <see cref="RandomizeSquadNames"/> names the
    /// other members, with the member counts clamped from the form's human boss minimum and maximum and the boss
    /// counts from its human boss boss minimum and maximum. The human names are the distinct species names of
    /// <see cref="_humanSpawns"/>, and the boss names those of <see cref="Data.HumanBossNames"/>.
    /// </summary>
    private void RandomizeHumanBossNames() {
        int minHumanBoss = Math.Clamp(settings.Int(SettingNames.HumanBossMin), 1, 3);
        int maxHumanBoss = Math.Clamp(settings.Int(SettingNames.HumanBossMax), minHumanBoss, 3);
        int minHumanBossBoss = Math.Clamp(settings.Int(SettingNames.HumanBossBossMin), 1, maxHumanBoss);
        int maxHumanBossBoss = Math.Clamp(settings.Int(SettingNames.HumanBossBossMax), minHumanBossBoss, maxHumanBoss);

        var humanNamesOriginal = _humanSpawns.SelectMany(x => x.SpawnList.Select(y => y.Name)).Distinct();
        List<string> humanNames = [.. humanNamesOriginal];
        List<string> humanBossNames = [.. data.HumanBossNames];

        foreach (var area in _areaList.Where(x => x.IsHumanBoss)) {
            area.SpawnEntries[0].SpawnList[0].Name = RandomHumanBossName(humanBossNames);

            if (area.IsHumanBossSquad) {
                RandomizeSquadNames(area, minHumanBoss, maxHumanBoss, minHumanBossBoss, maxHumanBossBoss, humanNames,
                    humanNamesOriginal, humanBossNames);
            }
        }
    }

    /// <summary>
    /// Draws from <see cref="_random"/> a member count from <paramref name="minHumanBoss"/> to
    /// <paramref name="maxHumanBoss"/>, then a boss count from <paramref name="minHumanBossBoss"/> to
    /// <paramref name="maxHumanBossBoss"/>. The first entry of <paramref name="area"/> counts as one member and one
    /// boss. Each following entry up to the member count gets a name for its first species, from
    /// <see cref="RandomHumanBossName"/> until the boss count is reached and from <see cref="RandomHumanName"/> after
    /// it. Then <paramref name="area"/> keeps only the first member count of entries.
    /// </summary>
    private void RandomizeSquadNames(AreaData area, int minHumanBoss, int maxHumanBoss, int minHumanBossBoss,
        int maxHumanBossBoss, List<string> humanNames, IEnumerable<string> humanNamesOriginal,
        List<string> humanBossNames) {
        int count = _random.Next(minHumanBoss, maxHumanBoss + 1);
        int bossCount = _random.Next(minHumanBossBoss, maxHumanBossBoss + 1);
        (int namesAdded, int bossNamesAdded) = (1, 1);

        while (namesAdded < count) {
            if (bossNamesAdded < bossCount) {
                area.SpawnEntries[namesAdded].SpawnList[0].Name = RandomHumanBossName(humanBossNames);
                ++bossNamesAdded;
            } else {
                area.SpawnEntries[namesAdded].SpawnList[0].Name = RandomHumanName(humanNames, humanNamesOriginal);
            }

            ++namesAdded;
        }

        area.SpawnEntries = area.SpawnEntries[..count];
    }

    /// <summary>
    /// Returns a name drawn with <see cref="RandomName"/> from <paramref name="humanNames"/>, which is refilled from
    /// <paramref name="humanNamesOriginal"/> when it runs empty.
    /// </summary>
    private string RandomHumanName(List<string> humanNames, IEnumerable<string> humanNamesOriginal) =>
        RandomName(humanNames, humanNamesOriginal);

    /// <summary>
    /// Returns a name drawn with <see cref="RandomName"/> from <paramref name="humanBossNames"/>, which is refilled
    /// from <see cref="Data.HumanBossNames"/> when it runs empty.
    /// </summary>
    private string RandomHumanBossName(List<string> humanBossNames) =>
        RandomName(humanBossNames, data.HumanBossNames);

    /// <summary>
    /// Gives the human bosses of each human boss area of <see cref="_areaList"/> new pals. For each area it draws from
    /// <see cref="_random"/> a pal count within the form's human boss pal minimum and maximum, then a boss pal count
    /// within its human boss pal boss minimum and maximum, each at most the area's entry count. Each entry keeps only
    /// its first species. Then each entry up to the pal count gets one pal added: a boss pal until the boss pal count
    /// is reached, a pal after it. The names are drawn with <see cref="RandomName"/> from the pals of
    /// <see cref="_basicSpawnsOriginal"/> and from the boss pals of <see cref="_bossSpawnsOriginal"/>.
    /// </summary>
    private void RandomizeHumanBossPals() {
        int minHumanBossPal = Math.Clamp(settings.Int(SettingNames.HumanBossPalMin), 0, 3);
        int maxHumanBossPal = Math.Clamp(settings.Int(SettingNames.HumanBossPalMax), minHumanBossPal, 3);
        int minHumanBossPalBoss = Math.Clamp(settings.Int(SettingNames.HumanBossPalBossMin), 0, maxHumanBossPal);
        int maxHumanBossPalBoss = Math.Clamp(settings.Int(SettingNames.HumanBossPalBossMax), minHumanBossPalBoss,
            maxHumanBossPal);

        var palNamesOriginal = _basicSpawnsOriginal.SelectMany(x => x.SpawnList.Where(y => data.IsPal(y))
            .Select(z => z.Name)).Distinct();
        var palBossNamesOriginal = _bossSpawnsOriginal.SelectMany(x => x.SpawnList
            .Where(y => data.IsBoss(y) && data.IsPal(y))
            .Select(z => z.Name)).Distinct();
        List<string> palNames = [.. palNamesOriginal];
        List<string> palBossNames = [.. palBossNamesOriginal];

        foreach (var area in _areaList.Where(x => x.IsHumanBoss)) {
            int count = _random.Next(Math.Min(area.SpawnEntries.Count, minHumanBossPal),
                Math.Min(area.SpawnEntries.Count, maxHumanBossPal) + 1);
            int bossCount = _random.Next(Math.Min(area.SpawnEntries.Count, minHumanBossPalBoss),
                Math.Min(area.SpawnEntries.Count, maxHumanBossPalBoss) + 1);
            (int namesAdded, int bossNamesAdded) = (0, 0);

            foreach (var entry in area.SpawnEntries) {
                entry.SpawnList = entry.SpawnList[..1];
            }

            while (namesAdded < count) {
                if (bossNamesAdded < bossCount) {
                    area.SpawnEntries[namesAdded].SpawnList.Add(new() { Name = RandomPalBossName() });
                    ++bossNamesAdded;
                } else {
                    area.SpawnEntries[namesAdded].SpawnList.Add(new() { Name = RandomPalName() });
                }

                ++namesAdded;
            }
        }

        string RandomPalName() => RandomName(palNames, palNamesOriginal);
        string RandomPalBossName() => RandomName(palBossNames, palBossNamesOriginal);
    }

    /// <summary>
    /// For each human boss area of <see cref="_areaList"/>, sets the levels of every species of each entry with
    /// <see cref="ApplyLevelRange"/>: the <see cref="LevelMultiplierEx"/> of an area outside a dungeon, cage and egg,
    /// the minimum level that the entry's first species had before as the average, a range of 0 and no rarity check.
    /// Then writes the area with <see cref="WriteAreaAsset"/>.
    /// </summary>
    private void ApplyHumanBossLevels() {
        foreach (var area in _areaList.Where(x => x.IsHumanBoss)) {
            foreach (var entry in area.SpawnEntries) {
                int level = entry.SpawnList[0].MinLevel;

                foreach (var spawnData in entry.SpawnList) {
                    ApplyLevelRange(spawnData, LevelMultiplierEx(spawnData, false, false, false), level, 0,
                        false);
                }
            }

            WriteAreaAsset(area);
        }
    }

    /// <summary>
    /// Draws an index from <see cref="_random"/>, removes the name at that index from <paramref name="names"/> and
    /// returns it. When <paramref name="names"/> is then empty, refills it from <paramref name="original"/>.
    /// </summary>
    private string RandomName(List<string> names, IEnumerable<string> original) {
        int index = _random.Next(names.Count);
        string name = names[index];
        names.RemoveAt(index);

        if (names.Count == 0) {
            names.AddRange(original);
        }

        return name;
    }

    /// <summary>
    /// Appends the total species count with the words <c>Total Entries</c>, an empty line and the form's options as
    /// indented JSON to the output log, and writes the log to <c>Palworld-Randomizer-Log.txt</c>. A file error is
    /// logged, not thrown.
    /// </summary>
    private void WriteOutputLog() {
        _outputLogBuilder.AppendJoin(' ', [_totalSpeciesCount, "Total Entries"]);
        _outputLogBuilder.AppendLine("\n");
        _outputLogBuilder.AppendLine(JsonConvert.SerializeObject(settings.Values, Formatting.Indented,
            new JsonSerializerSettings { Converters = [new JsonWriterDecimal()] }));

        try {
            File.WriteAllText("Palworld-Randomizer-Log.txt", _outputLogBuilder.ToString());
        } catch (IOException exception) {
            UAssetData.LogException(exception);
        } catch (UnauthorizedAccessException exception) {
            UAssetData.LogException(exception);
        }
    }

    /// <summary>
    /// When <c>autoSaveGenerationData</c> is set, writes <see cref="_areaList"/> as CSV and the form's options as
    /// indented JSON to the app data <c>Log</c> folder, in two files named by the current date and time. A file error
    /// is logged, not thrown.
    /// </summary>
    private void SaveGenerationData() {
        try {
            if (autoSaveGenerationData) {
                string date = $"{DateTime.Now:MM-dd-yy-HH-mm-ss}";
                Directory.CreateDirectory(UAssetData.AppDataPath("Log"));
                File.WriteAllText(UAssetData.AppDataPath(Path.Combine("Log", $"{date}.csv")),
                    FileModify.GenerateCSV(data, _areaList), Encoding.UTF8);
                File.WriteAllText(UAssetData.AppDataPath(Path.Combine("Log", $"{date}.json")),
                    JsonConvert.SerializeObject(settings.Values, Formatting.Indented,
                        new JsonSerializerSettings { Converters = [new JsonWriterDecimal()] }));
            }
        } catch (IOException exception) {
            UAssetData.LogException(exception);
        } catch (UnauthorizedAccessException exception) {
            UAssetData.LogException(exception);
        }
    }

    /// <summary>
    /// Runs a full generation: <see cref="GenerateSpawnLists"/>, then <see cref="RandomizeAndSaveAssets"/>.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="settings">The randomizer options.</param>
    /// <param name="outputLog">Whether to write the output log to Palworld-Randomizer-Log.txt.</param>
    /// <param name="autoSaveGenerationData">Whether to write the area list as CSV and the form options as JSON to the
    /// app data <c>Log</c> folder.</param>
    /// <returns>The generated areas.</returns>
    public static List<AreaData> GeneratePalSpawns(Data data, SettingValues settings, bool outputLog,
        bool autoSaveGenerationData = true) {
        Randomize run = new(data, settings, outputLog, autoSaveGenerationData);
        run.GenerateSpawnLists();
        return run.RandomizeAndSaveAssets();
    }
    /// <summary>
    /// Returns a random name from the pal list and the Terraria monsters, using an unseeded <see cref="Random"/>.
    /// </summary>
    public static string GetRandomPal(Data data) => ((string[])[.. data.PalList, .. data.TerrariaMonsters])[
        new Random().Next(data.PalList.Count + data.TerrariaMonsters.Count)];

    /// <summary>
    /// When <paramref name="autoSaveRestoreBackups"/> is set, writes <paramref name="areaList"/> as a timestamped CSV
    /// to the app data <c>Backups</c> folder. A file error is logged, not thrown.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="areaList">The areas to back up.</param>
    /// <param name="autoSaveRestoreBackups">Whether to write the backup.</param>
    public static void SaveBackup(Data data, List<AreaData> areaList, bool autoSaveRestoreBackups = true) {
        try {
            if (autoSaveRestoreBackups) {
                Directory.CreateDirectory(UAssetData.AppDataPath("Backups"));
                File.WriteAllText(UAssetData.AppDataPath(
                    Path.Combine("Backups", $"{DateTime.Now:MM-dd-yy-HH-mm-ss}.csv")),
                    FileModify.GenerateCSV(data, areaList), Encoding.UTF8);
            }
        } catch (IOException exception) {
            UAssetData.LogException(exception);
        } catch (UnauthorizedAccessException exception) {
            UAssetData.LogException(exception);
        }
    }

    /// <summary>
    /// When <paramref name="autoSaveRestoreBackups"/> is set, loads the most recently written CSV from the app data
    /// <c>Backups</c> and <c>Log</c> folders. A file error and an unknown character name are logged, not thrown.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="areaList">The current areas, returned when no backup is loaded.</param>
    /// <param name="autoSaveRestoreBackups">Whether to load a backup.</param>
    /// <returns>The areas read from the newest CSV, or <paramref name="areaList"/> when
    /// <paramref name="autoSaveRestoreBackups"/> is not set, no CSV exists or reading it failed with a logged
    /// error.</returns>
    public static List<AreaData> RestoreBackup(Data data, List<AreaData> areaList, bool autoSaveRestoreBackups = true) {
        try {
            if (autoSaveRestoreBackups) {
                DirectoryInfo backupDir = new(UAssetData.AppDataPath("Backups"));
                DirectoryInfo logDir = new(UAssetData.AppDataPath("Log"));
                string? backupPath = ((IEnumerable<FileInfo>) [
                    .. (backupDir.Exists ? backupDir.GetFiles("*.csv") : []),
                    .. (logDir.Exists ? logDir.GetFiles("*.csv") : [])])
                    .MaxBy(x => x.LastWriteTime)?.FullName;

                if (backupPath != null) {
                    return FileModify.ConvertCSV(data, backupPath);
                }
            }
        } catch (IOException exception) {
            UAssetData.LogException(exception);
        } catch (UnauthorizedAccessException exception) {
            UAssetData.LogException(exception);
        } catch (UnknownCharacterNameException exception) {
            UAssetData.LogException(exception);
        }

        return areaList;
    }

    /// <summary>
    /// Appends one line describing <paramref name="spawnData"/> to <paramref name="stringBuilder"/>:
    /// <see cref="Data.ResolvedName(SpawnData)"/>, a boss tag for a pal boss or the internal name for a human, the
    /// level range and the count range.
    /// </summary>
    private void Print(SpawnData spawnData, StringBuilder stringBuilder) {
        object[] nameAppend = data.IsPal(spawnData) ? [(data.IsBoss(spawnData) ? " {BOSS}" : "")]
            : [" (", spawnData.Name, ")"];
        object[] levelStrings = spawnData.MinLevel == spawnData.MaxLevel ? [spawnData.MinLevel]
            : [spawnData.MinLevel, "-", spawnData.MaxLevel];
        object[] countStrings = spawnData.MinCount == spawnData.MaxCount ? [spawnData.MinCount]
            : [spawnData.MinCount, "-", spawnData.MaxCount];
        stringBuilder.AppendJoin(null,
            ["  ", data.ResolvedName(spawnData), .. nameAppend, " <> Lv. ", .. levelStrings, ", Count: ",
                .. countStrings]);
        stringBuilder.AppendLine();
    }
    /// <summary>
    /// Appends the weight line (<see cref="PrintInfo(SpawnEntry, StringBuilder)"/>) and one line per spawn
    /// (<see cref="PrintEntries(SpawnEntry, StringBuilder)"/>) of <paramref name="spawnEntry"/> to
    /// <paramref name="stringBuilder"/>.
    /// </summary>
    private void Print(SpawnEntry spawnEntry, StringBuilder stringBuilder) {
        PrintInfo(spawnEntry, stringBuilder);
        PrintEntries(spawnEntry, stringBuilder);
    }
    /// <summary>
    /// Appends a line with the weight of <paramref name="spawnEntry"/>, followed by <c>(Night)</c> for a night-only
    /// group, to <paramref name="stringBuilder"/>.
    /// </summary>
    private static void PrintInfo(SpawnEntry spawnEntry, StringBuilder stringBuilder) {
        stringBuilder.AppendJoin(null, ["Weight: ", spawnEntry.Weight, (spawnEntry.NightOnly ? " (Night)" : "")]);
        stringBuilder.AppendLine();
    }
    /// <summary>
    /// Appends one line per spawn in <see cref="SpawnEntry.SpawnList"/> of <paramref name="spawnEntry"/> to
    /// <paramref name="stringBuilder"/>.
    /// </summary>
    private void PrintEntries(SpawnEntry spawnEntry, StringBuilder stringBuilder)
        => spawnEntry.SpawnList.ForEach(spawnData => Print(spawnData, stringBuilder));
}