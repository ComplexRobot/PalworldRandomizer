using System.IO;
using System.IO.Compression;
using System.Text;
using System.Text.RegularExpressions;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using PalworldRandomizer.Randomizer;
using PalworldRandomizer.Randomizer.PalSpawn;

namespace PalworldRandomizer.Serializer;

/// <summary>
/// Converts spawn areas to and from CSV files and PalSchema mod files.
/// </summary>
public static partial class FileModify {
    /// <summary>
    /// Writes <paramref name="areaList"/> to <paramref name="filename"/> as UTF-8 CSV.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="areaList">The areas to write.</param>
    /// <param name="filename">Path of the CSV file.</param>
    public static void SaveCSV(Data data, List<AreaData> areaList, string filename)
        => File.WriteAllText(filename, GenerateCSV(data, areaList), Encoding.UTF8);

    /// <summary>
    /// Builds CSV text for the areas: a header row, then one row per character spawn with its area's simple name and
    /// its group index. Weight and night-only are filled in only on the first row of each group. An area with no groups
    /// gets one row holding only its name.
    /// </summary>
    public static string GenerateCSV(Data data, List<AreaData> areaList) {
        StringBuilder stringBuilder = new();
        stringBuilder.AppendLine(
            "Area Name,Group Index,Weight,Night Only,"
                + "Character Name,Is Boss,Min. Level,Max. Level,Min. Count,Max. Count");

        foreach (AreaData area in areaList) {
            string areaName = area.SimpleName;

            if (area.SpawnEntries.Count == 0) {
                stringBuilder.Append(areaName);
                stringBuilder.Append(',', 9);
                stringBuilder.AppendLine();
                continue;
            }

            for (int i = 0; i < area.SpawnEntries.Count; ++i) {
                SpawnEntry entry = area.SpawnEntries[i];

                for (int j = 0; j < entry.SpawnList.Count; ++j) {
                    SpawnData spawnData = entry.SpawnList[j];
                    stringBuilder.AppendJoin(',', [areaName, i, (j == 0 ? entry.Weight : ""),
                            (j == 0 ? entry.NightOnly : ""), data.SimpleNameOf(spawnData), data.IsBoss(spawnData),
                            spawnData.MinLevel, spawnData.MaxLevel, spawnData.MinCount, spawnData.MaxCount]);
                    stringBuilder.AppendLine();
                }
            }
        }

        return stringBuilder.ToString();
    }

    /// <summary>
    /// Reads a CSV file in the format of <see cref="GenerateCSV"/>, skipping its header row, and returns a copy of all
    /// game areas in which each area named in the file has its spawn groups replaced by the file's rows. Groups left
    /// without spawns are then removed from every area, areas that differ from the game data are marked modified, and
    /// the list is sorted with <see cref="AreaData.AreaSortFunc"/>.
    /// </summary>
    public static List<AreaData> ConvertCSV(Data data, string filename) {
        string[] fileLines = File.ReadAllLines(filename, Encoding.UTF8)[1..];

        List<string[]> csvData =
            [.. fileLines.Select(x => x.Split(',').Select(x => x.Trim()).ToArray())/*.Where(x => x.Length > 1)*/];
        var areaDict = data.AreaDataCopy().ToDictionary(x => x.SimpleName, x => x);
        HashSet<string> addedNames = [];

        foreach (string[] list in csvData) {
            AreaData area = areaDict[list[0]];

            if (addedNames.Add(list[0])) {
                area.SpawnEntries = [];
            }

            if (list[1].Length == 0) {
                continue;
            }

            int spawnIndex = int.Parse(list[1]);

            while (area.SpawnEntries.Count < spawnIndex + 1) {
                area.SpawnEntries.Add(new());
            }

            SpawnEntry spawnEntry = area.SpawnEntries[spawnIndex];

            if (list[2].Length != 0) {
                spawnEntry.Weight = int.Parse(list[2]);
            }

            if (list[3].Length != 0) {
                spawnEntry.NightOnly = bool.Parse(list[3]);
            }

            if (!data.SimpleName.TryGetValue(list[4], out string? palName)) {
                if (data.PalData.ContainsKey(list[4])) {
                    palName = list[4];
                } else {
                    throw new UnknownCharacterNameException(list[4]);
                }
            }

            spawnEntry.SpawnList.Add(new() {
                Name = data.NameForBossFlag(palName, bool.Parse(list[5])),
                MinLevel = (int)uint.Parse(list[6]),
                MaxLevel = (int)uint.Parse(list[7]),
                MinCount = (int)uint.Parse(list[8]),
                MaxCount = (int)uint.Parse(list[9])
            });
        }

        List<AreaData> areaList = [.. areaDict.Values];
        areaList.ForEach(area => area.SpawnEntries.RemoveAll(entry => entry.SpawnList.Count == 0));
        data.AreaForEachIfDiff(areaList, area => area.Modified = true);
        areaList.Sort(AreaData.AreaSortFunc);
        return areaList;
    }

    /// <summary>
    /// One JSON file to write into a PalSchema ZIP archive.
    /// </summary>
    public class PalSchemaJson {
        /// <summary>Path of the file inside the archive's CustomPalSpawns folder.</summary>
        public string FilePath { get; set; } = string.Empty;
        /// <summary>JSON text written as the file's content.</summary>
        public string JsonData { get; set; } = string.Empty;
    }

    /// <summary>
    /// Writes the files from <see cref="GeneratePalSchema"/> into a new ZIP archive at <paramref name="filename"/>
    /// under a CustomPalSpawns folder, as UTF-8.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="areaList">List of areas to create a PalSchema from.</param>
    /// <param name="settings">The randomizer settings the PalSchema files take their options from.</param>
    /// <param name="filename">Path of the ZIP archive.</param>
    public static void SavePalSchema(Data data, List<AreaData> areaList, SettingValues settings, string filename) {
        List<PalSchemaJson> schemaList = GeneratePalSchema(data, areaList, settings);

        using FileStream fileStream = File.Create(filename);
        using ZipArchive zipArchive = new(fileStream, ZipArchiveMode.Create);

        foreach (PalSchemaJson schema in schemaList) {
            using Stream entryStream = zipArchive.CreateEntry($"CustomPalSpawns/" + schema.FilePath).Open();
            using StreamWriter streamWriter = new(entryStream, Encoding.UTF8);
            streamWriter.Write(schema.JsonData);
        }
    }

    /// <summary>
    /// Creates a list of <see cref="PalSchemaJson"/> containing spawn data.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="areaList">List of areas to create a PalSchema from.</param>
    /// <param name="settings">The randomizer settings the PalSchema files take their options from.</param>
    public static List<PalSchemaJson> GeneratePalSchema(Data data, List<AreaData> areaList, SettingValues settings) {
        Dictionary<string, GameStruct> palSpawnSchema = [];
        Dictionary<string, GameStruct> humanBossSchema = [];
        Dictionary<string, GameStruct> eggSchema = [];

        float eggRespawnTime = settings.EggRespawnTime();

        foreach (var area in areaList.Where(x => !x.IsCage)) {
            if (area.IsEgg) {
                AddEggSchema(area, eggRespawnTime, eggSchema);
            } else if (area.IsPal) {
                AddPalSpawnSchema(data, area, palSpawnSchema);
            } else if (area.IsHumanBossMono) {
                AddHumanBossMonoSchema(area, humanBossSchema);
            } else if (area.IsHumanBossSquad) {
                AddHumanBossSquadSchema(area, humanBossSchema);
            }
        }

        List<PalSchemaJson> schemas = [];

        if (palSpawnSchema.Count != 0) {
            schemas.Add(new() {
                FilePath = $"blueprints/PalSpawns.json",
                JsonData = JsonConvert.SerializeObject(palSpawnSchema, Formatting.Indented, JsonSerializerSettings),
            });
        }

        if (humanBossSchema.Count != 0) {
            schemas.Add(new() {
                FilePath = $"blueprints/HumanBossSpawns.json",
                JsonData = JsonConvert.SerializeObject(humanBossSchema, Formatting.Indented, JsonSerializerSettings),
            });
        }

        if (eggSchema.Count != 0) {
            schemas.Add(new() {
                FilePath = $"blueprints/EggSpawns.json",
                JsonData = JsonConvert.SerializeObject(eggSchema, Formatting.Indented, JsonSerializerSettings),
            });
        }

        AddCageSchemas(data, areaList, schemas);
        AddDamageCapSchemas(data, areaList, settings, schemas);

        return schemas;
    }

    /// <summary>
    /// Adds to <paramref name="eggSchema"/> the egg spawner of <paramref name="area"/>, keyed by its class name, with
    /// one lottery entry per spawn group and the respawn time <paramref name="eggRespawnTime"/>.
    /// </summary>
    private static void AddEggSchema(AreaData area, float eggRespawnTime, Dictionary<string, GameStruct> eggSchema)
        => eggSchema.Add($"{area.FileNameWithoutExtension}_C",
            new GameStruct {
                SpawnPalEggLotteryDataArray = [.. area.SpawnEntries.Select(entry =>
                    new GameStruct {
                        PalEggData = new() { PalMonsterId = new() { Key = entry.SpawnList[0].Name } },
                        Weight_F = entry.Weight / 40.0f,
                    }
                )],
                RespawnTimeMinutesObtained = eggRespawnTime,
            }
        );

    /// <summary>
    /// Adds to <paramref name="palSpawnSchema"/> the pal spawner of <paramref name="area"/>, keyed by its class name,
    /// with one spawn group per entry: its weight, a night-only time when set, and each spawn's character, levels and
    /// counts.
    /// </summary>
    private static void AddPalSpawnSchema(Data data, AreaData area, Dictionary<string, GameStruct> palSpawnSchema)
        => palSpawnSchema.Add($"{area.FileNameWithoutExtension}_C",
            new GameStruct {
                SpawnGroupList = [.. area.SpawnEntries.Select(entry => {
                    var spawnEntry = new GameStruct {
                        Weight = entry.Weight,
                    };

                    if (entry.NightOnly) {
                        spawnEntry.OnlyTime = "Night";
                    }

                    spawnEntry.PalList = [.. entry.SpawnList.Select(spawn => {
                        var spawnData = new GameStruct();

                        if (data.IsPal(spawn)) {
                            spawnData.PalId = new() { Key = PalNameNoneCheck(spawn.Name) };
                        } else {
                            spawnData.NPCID = new() { Key = spawn.Name };
                        }

                        spawnData.Level = spawn.MinLevel;
                        spawnData.Level_Max = spawn.MaxLevel;
                        spawnData.Num = spawn.MinCount;
                        spawnData.Num_Max = spawn.MaxCount;

                        return spawnData;
                    })];

                    return spawnEntry;
                })]
            }
        );

    /// <summary>
    /// Adds to <paramref name="humanBossSchema"/> the single human boss spawner of <paramref name="area"/>, keyed by
    /// its class name. The human and its partner pal are the first two spawns of the first group, and the level is
    /// the first spawn's minimum level. A name with no spawn stays "None".
    /// </summary>
    private static void AddHumanBossMonoSchema(AreaData area, Dictionary<string, GameStruct> humanBossSchema) {
        var gameStruct = new GameStruct() {
            HumanName = new() { Key = "None" },
            OtomoName = new() { Key = "None" },
        };

        if (area.SpawnEntries.Count > 0) {
            if (area.SpawnEntries[0].SpawnList.Count > 0) {
                gameStruct.HumanName.Key = PalNameNoneCheck(area.SpawnEntries[0].SpawnList[0].Name);
                gameStruct.Level = area.SpawnEntries[0].SpawnList[0].MinLevel;
            }

            if (area.SpawnEntries[0].SpawnList.Count > 1) {
                gameStruct.OtomoName.Key = PalNameNoneCheck(area.SpawnEntries[0].SpawnList[1].Name);
            }
        }

        humanBossSchema.Add($"{area.FileNameWithoutExtension}_C", gameStruct);
    }

    /// <summary>
    /// Adds to <paramref name="humanBossSchema"/> the human boss squad spawner of <paramref name="area"/>, keyed by its
    /// class name. Each of the first three spawn groups fills one spawn point: the human and partner pal from its first
    /// two spawns and the level from the first spawn's minimum level. A point whose group has no spawn keeps the human
    /// name "None".
    /// </summary>
    private static void AddHumanBossSquadSchema(AreaData area, Dictionary<string, GameStruct> humanBossSchema) {
        var gameStruct = new GameStruct() {
            BP_NPCSpawnPointComponent = new() { NPCName = new() { Key = "None" } },
            BP_NPCSpawnPointComponent1 = new() { NPCName = new() { Key = "None" } },
            BP_NPCSpawnPointComponent2 = new() { NPCName = new() { Key = "None" } },
        };

        GameStruct[] components = [
            gameStruct.BP_NPCSpawnPointComponent,
            gameStruct.BP_NPCSpawnPointComponent1,
            gameStruct.BP_NPCSpawnPointComponent2,
        ];

        for (int i = 0; i < area.SpawnEntries.Count && i < 3; ++i) {
            if (area.SpawnEntries[i].SpawnList.Count > 0) {
                components[i].NPCName.Key = PalNameNoneCheck(area.SpawnEntries[i].SpawnList[0].Name);

                if (area.SpawnEntries[i].SpawnList.Count > 1) {
                    components[i].OtomoName =
                        new() { Key = PalNameNoneCheck(area.SpawnEntries[i].SpawnList[1].Name) };
                }

                components[i].OverrideLevel = area.SpawnEntries[i].SpawnList[0].MinLevel;
            }
        }

        humanBossSchema.Add($"{area.FileNameWithoutExtension}_C", gameStruct);
    }

    /// <summary>Returns "None" for the name "RowName" and any other name unchanged.</summary>
    private static string PalNameNoneCheck(string name) => name is "RowName" ? "None" : name;

    /// <summary>
    /// When <paramref name="areaList"/> holds cages, adds to <paramref name="schemas"/> a raw/Cages.json file for the
    /// captured cage table: a "*" row set to null, then one numbered row per spawn group of every game cage, where a
    /// cage in the list gives its own spawn groups.
    /// </summary>
    private static void AddCageSchemas(Data data, List<AreaData> areaList, List<PalSchemaJson> schemas) {
        IEnumerable<AreaData> cages = areaList.Where(x => x.IsCage);

        if (cages.Any()) {
            Dictionary<string, Dictionary<string, GameStruct?>> cageSchema = new() { ["DT_CapturedCagePal"] = [] };
            var originalCageList = data.AreaDataCopy().Where(x => x.IsCage);

            // Save the changed cages - unmodified cages remain vanilla
            foreach (var area in cages) {
                originalCageList.First(x => x.SimpleName == area.SimpleName).SpawnEntries = area.SpawnEntries;
            }

            cageSchema["DT_CapturedCagePal"].Add("*", null);

            int cageIndex = 0;

            foreach (var area in originalCageList) {
                foreach (var entry in area.SpawnEntries) {
                    cageSchema["DT_CapturedCagePal"].Add($"{++cageIndex}",
                        new GameStruct {
                            FieldName = area.Filename,
                            PalId_S = entry.SpawnList[0].Name,
                            Weight_F = entry.Weight / 10.0f,
                            MinLevel = entry.SpawnList[0].MinLevel,
                            MaxLevel = entry.SpawnList[0].MaxLevel,
                        }
                    );
                }
            }

            schemas.Add(new() {
                FilePath = "raw/Cages.json",
                JsonData = JsonConvert.SerializeObject(cageSchema, Formatting.Indented, JsonSerializerSettings),
            });
        }
    }

    /// <summary>
    /// Adds to <paramref name="schemas"/> a raw/DamageMultiplierCaps.json file that caps the enemy damage rate of each
    /// character in <paramref name="areaList"/> whose rate is above the cap of its kind in <paramref name="settings"/>:
    /// human, human boss, predator or raid. Adds no file when no character is above its cap.
    /// </summary>
    private static void AddDamageCapSchemas(Data data, List<AreaData> areaList, SettingValues settings,
        List<PalSchemaJson> schemas) {
        // Damage Multiplier Caps
        decimal humanDamageCap = Math.Max(0, settings.Decimal(SettingNames.HumanDamageCap));
        decimal humanBossDamageCap = Math.Max(0, settings.Decimal(SettingNames.HumanBossDamageCap));
        decimal predatorDamageCap = Math.Max(0, settings.Decimal(SettingNames.PredatorDamageCap));
        decimal raidDamageCap = Math.Max(0, settings.Decimal(SettingNames.RaidDamageCap));

        Dictionary<string, decimal> humanDamageCaps = [];
        Dictionary<string, decimal> palDamageCaps = [];
        var usedNames = areaList.SelectMany(x => x.SpawnEntries.SelectMany(y => y.SpawnList.Select(z => z.Name)))
            .Distinct().ToDictionary(x => x, x => data.PalData[x]);

        foreach (var (name, characterData) in usedNames) {
            decimal cap = characterData switch {
                { IsPal: false, IsBoss: false } => humanDamageCap,
                { IsPal: false, IsBoss: true } => humanBossDamageCap,
                { IsPal: true} when name.StartsWith("PREDATOR_", StringComparison.OrdinalIgnoreCase) =>
                    predatorDamageCap,
                { IsPal: true} when name.StartsWith("RAID_", StringComparison.OrdinalIgnoreCase) => raidDamageCap,
                _ => decimal.MaxValue,
            };

            if ((decimal)characterData.EnemyInflictDamageRate > cap) {
                (characterData.IsPal switch { true => palDamageCaps, false => humanDamageCaps }).Add(name, cap);
            }
        }

        Dictionary<string, Dictionary<string, Dictionary<string, decimal>>> damageCapSchemas = [];

        AddDamageCaps("DT_PalHumanParameter", humanDamageCaps, damageCapSchemas);
        AddDamageCaps("DT_PalMonsterParameter", palDamageCaps, damageCapSchemas);

        if (damageCapSchemas.Count > 0) {
            schemas.Add(new() {
                FilePath = "raw/DamageMultiplierCaps.json",
                JsonData = JsonConvert.SerializeObject(damageCapSchemas, Formatting.Indented),
            });
        }
    }

    /// <summary>
    /// When <paramref name="damageCaps"/> is not empty, adds to <paramref name="damageCapSchemas"/> the data table
    /// <paramref name="dataTableName"/> with one row per character that sets its EnemyInflictDamageRate to its cap.
    /// </summary>
    private static void AddDamageCaps(string dataTableName, Dictionary<string, decimal> damageCaps,
        Dictionary<string, Dictionary<string, Dictionary<string, decimal>>> damageCapSchemas) {
        if (damageCaps.Count > 0) {
            damageCapSchemas.Add(dataTableName, damageCaps.ToDictionary(
                x => x.Key,
                x => new Dictionary<string, decimal> { { "EnemyInflictDamageRate", x.Value } }
            ));
        }
    }

    /// <summary>
    /// Applies a PalSchema ZIP or JSON file to a copy of the game areas. Areas that differ from the game data are
    /// marked modified and the list is sorted with <see cref="AreaData.AreaSortFunc"/>.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="filename">Path of the PalSchema ZIP or JSON file.</param>
    /// <returns>The game areas with the PalSchema applied.</returns>
    public static List<AreaData> LoadPalSchema(Data data, string filename) {
        List<AreaData> areaList = data.AreaDataCopy();

        if (string.Equals(Path.GetExtension(filename), ".zip", StringComparison.OrdinalIgnoreCase)) {
            ConvertPalSchemaZIP(areaList, filename);
        } else {
            ConvertPalSchemaJSON(areaList, File.ReadAllText(filename, Encoding.UTF8));
        }

        data.AreaForEachIfDiff(areaList, x => x.Modified = true);
        areaList.Sort(AreaData.AreaSortFunc);
        return areaList;
    }

    /// <summary>
    /// Applies every entry of a PalSchema ZIP archive whose name ends in .json to the areas with
    /// <see cref="ConvertPalSchemaJSON"/>.
    /// </summary>
    public static void ConvertPalSchemaZIP(List<AreaData> areaList, string filename) {
        using ZipArchive zipArchive = ZipFile.OpenRead(filename);

        foreach (ZipArchiveEntry entry in zipArchive.Entries) {
            if (!string.Equals(Path.GetExtension(entry.Name), ".json", StringComparison.OrdinalIgnoreCase)) {
                continue;
            }

            using Stream entryStream = entry.Open();
            using StreamReader streamReader = new(entryStream, Encoding.UTF8);
            ConvertPalSchemaJSON(areaList, streamReader.ReadToEnd());
        }
    }

    /// <summary>JSON serializer settings with a custom converter for <see cref="GameStruct"/>s.</summary>
    public static JsonSerializerSettings JsonSerializerSettings { get; } =
        new() { Converters = [new JsonConverterGameStruct()] };
    /// <summary>JSON serializer with a custom <see cref="GameStruct"/> converter.</summary>
    public static JsonSerializer JsonSerializer { get; } = JsonSerializer.CreateDefault(JsonSerializerSettings);

    /// <summary>
    /// Matches a PalSchema blueprint key: a class name ending in "_C", optionally preceded by a "/Game/Pal/Blueprint/"
    /// path and package. Captures the groups "folder", "package" and "class", the class name without its "_C" suffix.
    /// </summary>
    [GeneratedRegex("^(/Game/Pal/Blueprint/(?<folder>.+?)/(?<package>[^./]+)\\.)?(?<class>[^./]+?)_C$",
        RegexOptions.ExplicitCapture)]
    private static partial Regex schemaPathRegex();

    /// <summary>
    /// Replaces the data in the area list with that of a PalSchema json file.
    /// </summary>
    /// <param name="areaList">List of areas to mutate.</param>
    /// <param name="jsonData">Json-formatted string in PalSchema format.</param>
    public static void ConvertPalSchemaJSON(List<AreaData> areaList, string jsonData) {
        var areaDict = JsonConvert.DeserializeObject<Dictionary<string, JObject>>(jsonData);

        if (areaDict == null) {
            return;
        }

        foreach (var (key, value) in areaDict) {
            if (key == "DT_CapturedCagePal") {
                ApplyCageTable(areaList, value);
            } else {
                ApplyBlueprint(areaList, key, value);
            }
        }
    }

    /// <summary>
    /// Replaces the spawn groups of every cage in <paramref name="areaList"/> with the rows of the captured cage table
    /// <paramref name="value"/>, one group per row, added to the cage the row's field name names. Does nothing when the
    /// table reads as null.
    /// </summary>
    private static void ApplyCageTable(List<AreaData> areaList, JObject value) {
        var dataTable = value.ToObject<Dictionary<string, GameStruct>>(JsonSerializer);

        if (dataTable == null) {
            return;
        }

        var cageDictionary = areaList.Where(x => x.IsCage).ToDictionary(x => x.Filename, x => x);

        foreach (var (_, area) in cageDictionary) {
            area.SpawnEntries.Clear();
        }

        foreach (var (_, entry) in dataTable) {
            if (entry == null) {
                continue;
            }

            cageDictionary[entry.FieldName].SpawnEntries.Add(new SpawnEntry {
                Weight = Convert.ToInt32(entry.Weight_F * 10),
                SpawnList = [
                    new SpawnData {
                        Name = entry.PalId_S,
                        MinLevel = entry.MinLevel,
                        MaxLevel = entry.MaxLevel
                    }
                ]
            });
        }
    }

    /// <summary>
    /// Replaces the spawn groups of the area in <paramref name="areaList"/> whose file name matches the class of the
    /// blueprint key <paramref name="key"/> with the spawner <paramref name="value"/>, read by the spawner kind the
    /// class name starts with. Does nothing when the key does not match, no area has that name or the spawner reads as
    /// null. Throws for a class name of no known spawner kind.
    /// </summary>
    private static void ApplyBlueprint(List<AreaData> areaList, string key, JObject value) {
        Match regexMatch = schemaPathRegex().Match(key);

        if (!regexMatch.Success) {
            return;
        }

        var area = areaList.Find(x => x.FileNameWithoutExtension.Equals(regexMatch.Groups["class"].Value,
            StringComparison.OrdinalIgnoreCase));

        if (area == null) {
            return;
        }

        var spawner = value.ToObject<GameStruct>(JsonSerializer);

        if (spawner == null) {
            return;
        }

        area.SpawnEntries = regexMatch.Groups["class"].Value switch {
            var x when x.StartsWith("BP_PalSpawner_Sheets_", StringComparison.OrdinalIgnoreCase) =>
                [.. spawner.PalSpawnsToSpawnEntries()],
            var x when x.StartsWith("bp_palmapobjectspawner_", StringComparison.OrdinalIgnoreCase) =>
                [.. spawner.PalEggsToSpawnEntries()],
            var x when x.StartsWith("BP_MonoNPCSpawnerBossBase_", StringComparison.OrdinalIgnoreCase) =>
                [.. spawner.HumanBossMonoToSpawnEntries()],
            var x when x.StartsWith("BP_SquadNPCSpawnerBossBase_", StringComparison.OrdinalIgnoreCase) =>
                [.. spawner.HumanBossSquadToSpawnEntries()],
            var x => throw new Exception($"Unidentified spawn type '{x}'"),
        };
    }
}