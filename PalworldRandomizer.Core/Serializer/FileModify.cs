using System.IO;
using System.IO.Compression;
using System.Text;
using System.Text.RegularExpressions;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Converts spawn areas to and from CSV files and PalSchema mod files.
/// </summary>
public static class FileModify {
    /// <summary>The full name of this class in version 2.16.6, which the texts of its errors hold.</summary>
    private const string _releasedClassName = "PalworldRandomizer.FileModify";

    /// <summary>
    /// Writes <paramref name="areaList"/> to <paramref name="filename"/> as UTF-8 CSV.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="areaList">The areas to write.</param>
    /// <param name="filename">Path of the CSV file.</param>
    public static void SaveCsv(Data data, List<AreaData> areaList, string filename)
        => File.WriteAllText(filename, GenerateCsv(data, areaList), Encoding.UTF8);

    /// <summary>
    /// Builds CSV text for the areas: a header row, then one row per character spawn with its area's simple name and
    /// its group index. Weight and night-only are filled in only on the first row of each group. An area with no groups
    /// gets one row holding only its name.
    /// </summary>
    public static string GenerateCsv(Data data, List<AreaData> areaList) {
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
    /// Reads the lines of a CSV file in the format of <see cref="GenerateCsv"/>, skipping its header row, and returns a
    /// copy of all game areas in which each area named in the file has its spawn groups replaced by the file's rows.
    /// Groups left without spawns are then removed from every area, areas that differ from the game data are marked
    /// modified, and the list is sorted with <see cref="AreaData.AreaSortFunc"/>.
    /// </summary>
    public static List<AreaData> ConvertCsv(Data data, string[] lines) {
        List<string[]> csvData =
            [.. lines[1..].Select(x => x.Split(',').Select(x => x.Trim()).ToArray())/*.Where(x => x.Length > 1)*/];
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
        Dictionary<string, GameStruct> eggSchema = [];

        float eggRespawnTime = settings.EggRespawnTime();

        foreach (var area in areaList.Where(x => !x.IsCage)) {
            if (area.IsEgg) {
                AddEggSchema(area, eggRespawnTime, eggSchema);
            } else if (area.IsPal) {
                AddPalSpawnSchema(data, area, palSpawnSchema);
            }
        }

        List<PalSchemaJson> schemas = [];

        if (palSpawnSchema.Count != 0) {
            schemas.Add(new() {
                FilePath = $"blueprints/PalSpawns.json",
                JsonData = Serialize(palSpawnSchema),
            });
        }

        if (eggSchema.Count != 0) {
            schemas.Add(new() {
                FilePath = $"blueprints/EggSpawns.json",
                JsonData = Serialize(eggSchema),
            });
        }

        AddCageSchemas(data, areaList, schemas);

        return schemas;
    }

    /// <summary>
    /// Adds to <paramref name="eggSchema"/> the egg spawner of <paramref name="area"/>, keyed by its class name, with
    /// one lottery entry per spawn group and the respawn time <paramref name="eggRespawnTime"/>.
    /// </summary>
    private static void AddEggSchema(AreaData area, float eggRespawnTime, Dictionary<string, GameStruct> eggSchema)
        => eggSchema.Add($"{area.FileNameWithoutExtension}{UnrealNames.ClassSuffix}",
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
    /// with one spawn group per entry: its weight, its time of day, and each spawn's character, levels and counts. The
    /// name field of the kind that a character is not holds "None".
    /// </summary>
    private static void AddPalSpawnSchema(Data data, AreaData area, Dictionary<string, GameStruct> palSpawnSchema)
        => palSpawnSchema.Add($"{area.FileNameWithoutExtension}{UnrealNames.ClassSuffix}",
            new GameStruct {
                SpawnGroupList = [.. area.SpawnEntries.Select(entry =>
                    new GameStruct {
                        Weight = entry.Weight,
                        OnlyTime = entry.NightOnly ? CharacterNames.Night : CharacterNames.AnyTime,
                        PalList = [.. entry.SpawnList.Select(spawn =>
                            new GameStruct {
                                PalId = new() { Key = data.IsPal(spawn) ? spawn.Name : UnrealNames.None },
                                NpcId = new() { Key = data.IsPal(spawn) ? UnrealNames.None : spawn.Name },
                                Level = spawn.MinLevel,
                                Level_Max = spawn.MaxLevel,
                                Num = spawn.MinCount,
                                Num_Max = spawn.MaxCount,
                            }
                        )],
                    }
                )]
            }
        );

    /// <summary>
    /// When <paramref name="areaList"/> holds cages, adds to <paramref name="schemas"/> a raw/Cages.json file for the
    /// captured cage table: a "*" row set to null, then one numbered row per spawn group of every game cage, where a
    /// cage in the list gives its own spawn groups.
    /// </summary>
    private static void AddCageSchemas(Data data, List<AreaData> areaList, List<PalSchemaJson> schemas) {
        IEnumerable<AreaData> cages = areaList.Where(x => x.IsCage);

        if (cages.Any()) {
            Dictionary<string, Dictionary<string, GameStruct?>> cageSchema =
                new() { [AssetPaths.CapturedCageTableName] = [] };
            var originalCageList = data.AreaDataCopy().Where(x => x.IsCage);

            // Save the changed cages - unmodified cages remain vanilla
            foreach (var area in cages) {
                originalCageList.First(x => x.SimpleName == area.SimpleName).SpawnEntries = area.SpawnEntries;
            }

            cageSchema[AssetPaths.CapturedCageTableName].Add("*", null);

            int cageIndex = 0;

            foreach (var area in originalCageList) {
                foreach (var entry in area.SpawnEntries) {
                    cageSchema[AssetPaths.CapturedCageTableName].Add($"{++cageIndex}",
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
                JsonData = Serialize(cageSchema),
            });
        }
    }

    /// <summary>
    /// Applies a PalSchema ZIP or JSON file to a copy of the game areas, which keep the order of the game data. Areas
    /// that differ from the game data are marked modified.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="filename">Path of the PalSchema ZIP or JSON file.</param>
    /// <returns>The game areas with the PalSchema applied.</returns>
    public static List<AreaData> LoadPalSchema(Data data, string filename) {
        List<AreaData> areaList = data.AreaDataCopy();

        if (string.Equals(Path.GetExtension(filename), ".zip", StringComparison.OrdinalIgnoreCase)) {
            ConvertPalSchemaZip(data, areaList, filename);
        } else {
            ConvertPalSchemaJson(data, areaList, File.ReadAllText(filename, Encoding.UTF8));
        }

        data.AreaForEachIfDiff(areaList, x => x.Modified = true);
        return areaList;
    }

    /// <summary>
    /// Applies every entry of a PalSchema ZIP archive whose name ends in .json to the areas with
    /// <see cref="ConvertPalSchemaJson"/>.
    /// </summary>
    public static void ConvertPalSchemaZip(Data data, List<AreaData> areaList, string filename) {
        using ZipArchive zipArchive = ZipFile.OpenRead(filename);

        foreach (ZipArchiveEntry entry in zipArchive.Entries) {
            if (!string.Equals(Path.GetExtension(entry.Name), ".json", StringComparison.OrdinalIgnoreCase)) {
                continue;
            }

            using Stream entryStream = entry.Open();
            using StreamReader streamReader = new(entryStream, Encoding.UTF8);
            ConvertPalSchemaJson(data, areaList, streamReader.ReadToEnd());
        }
    }

    /// <summary>The schema as indented JSON, written with a custom <see cref="GameStruct"/> converter.</summary>
    private static string Serialize(object schema) =>
        JsonConvert.SerializeObject(schema, Formatting.Indented, new JsonConverterGameStruct());

    /// <summary>Creates a JSON serializer with a custom <see cref="GameStruct"/> converter.</summary>
    private static JsonSerializer CreateSerializer() =>
        JsonSerializer.CreateDefault(new() { Converters = [new JsonConverterGameStruct()] });

    /// <summary>
    /// Replaces the data in the area list with that of a PalSchema json file. Throws when the file names a character
    /// that the game data does not know.
    /// </summary>
    /// <param name="data">The game data, as <see cref="Data.Load(VfsFileProvider)"/> returns it.</param>
    /// <param name="areaList">List of areas to mutate.</param>
    /// <param name="jsonData">Json-formatted string in PalSchema format.</param>
    public static void ConvertPalSchemaJson(Data data, List<AreaData> areaList, string jsonData) {
        var areaDict = JsonConvert.DeserializeObject<Dictionary<string, JObject>>(jsonData);

        if (areaDict == null) {
            return;
        }

        foreach (var (key, value) in areaDict) {
            if (key == AssetPaths.CapturedCageTableName) {
                ApplyCageTable(data, areaList, value);
            } else {
                ApplyBlueprint(data, areaList, key, value);
            }
        }
    }

    /// <summary>
    /// Replaces the spawn groups of every cage in <paramref name="areaList"/> with the rows of the captured cage table
    /// <paramref name="value"/>, one group per row, added to the cage the row's field name names.
    /// </summary>
    private static void ApplyCageTable(Data data, List<AreaData> areaList, JObject value) {
        var dataTable = ReadSchema<Dictionary<string, PalCapturedCageInfoDatabaseRow?>,
            Dictionary<string, GameStruct>>(value);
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

        CheckCharacters(data, [.. cageDictionary.Values.SelectMany(area => area.SpawnEntries)]);
    }

    /// <summary>
    /// Replaces the spawn groups of the area in <paramref name="areaList"/> whose file name matches the class of the
    /// blueprint key <paramref name="key"/> with the spawner <paramref name="value"/>, read by the spawner kind the
    /// class name starts with. Does nothing when the key does not match, no area has that name or the class name is of
    /// no known spawner kind.
    /// </summary>
    private static void ApplyBlueprint(Data data, List<AreaData> areaList, string key, JObject value) {
        Match regexMatch = NamePatterns.SchemaPathRegex().Match(key);

        if (!regexMatch.Success) {
            return;
        }

        string className = regexMatch.Groups["class"].Value;
        var area = areaList.Find(x => x.FileNameWithoutExtension.Equals(className, StringComparison.OrdinalIgnoreCase));

        if (area == null) {
            return;
        }

        if (className.StartsWith(NameAffixes.PalSpawnerSheetsPrefix, StringComparison.OrdinalIgnoreCase)) {
            area.SpawnEntries = [.. ReadSchema<PalSpawner, GameStruct>(value).PalSpawnsToSpawnEntries()];
            CheckCharacters(data, area.SpawnEntries);
        } else if (className.StartsWith(NameAffixes.EggSpawnerPrefix, StringComparison.OrdinalIgnoreCase)) {
            area.SpawnEntries = [.. ReadSchema<PalMapObject.SpawnerPalEgg, GameStruct>(value).PalEggsToSpawnEntries()];
            CheckCharacters(data, area.SpawnEntries);
        }
    }

    /// <summary>
    /// Throws when <paramref name="spawnEntries"/> names a character that the game data does not know.
    /// </summary>
    private static void CheckCharacters(Data data, List<SpawnEntry> spawnEntries) =>
        spawnEntries.ForEach(entry => entry.SpawnList.ForEach(spawnData => data.IsPal(spawnData)));

    /// <summary>
    /// Reads <paramref name="value"/> through <typeparamref name="TSchema"/>, which gives every field that the file
    /// leaves out its default and converts every other value to the type of its field or throws. The text of that error
    /// names the class as version 2.16.6 does.
    /// </summary>
    private static TResult ReadSchema<TSchema, TResult>(JObject value) {
        try {
            return JObject.FromObject(value.ToObject<TSchema>()!).ToObject<TResult>(CreateSerializer())!;
        } catch (JsonSerializationException exception) {
            throw new JsonSerializationException(
                exception.Message.Replace(typeof(FileModify).FullName!, _releasedClassName), exception);
        }
    }

    /// <summary>The name of a character in a PalSchema file.</summary>
    private class PalMonsterData {
        /// <summary>The internal character name.</summary>
        public string? Key { get; init; }
    }

    /// <summary>One character of a spawn group in a PalSchema file.</summary>
    private class PalSpawnerOneTribeInfo {
        /// <summary>The pal, or no name for a human.</summary>
        public PalMonsterData PalId { get; init; } = new();
        /// <summary>The human, or no name for a pal.</summary>
        public PalMonsterData NpcId { get; init; } = new();
        /// <summary>The lowest level.</summary>
        public int Level { get; init; } = 1;
        /// <summary>The highest level.</summary>
        public int Level_Max { get; init; } = 1;
        /// <summary>The smallest count.</summary>
        public int Num { get; init; } = 1;
        /// <summary>The largest count.</summary>
        public int Num_Max { get; init; } = 1;
    }

    /// <summary>One spawn group of a pal spawner in a PalSchema file.</summary>
    private class PalSpawnerGroupInfo {
        /// <summary>The weight of the group.</summary>
        public int Weight { get; init; } = 1;
        /// <summary>The time of day of the group.</summary>
        public string OnlyTime { get; init; } = CharacterNames.AnyTime;
        /// <summary>The characters of the group.</summary>
        public PalSpawnerOneTribeInfo[] PalList { get; init; } = [];
    }

    /// <summary>A pal spawner in a PalSchema file.</summary>
    private class PalSpawner {
        /// <summary>The spawn groups.</summary>
        public PalSpawnerGroupInfo[] SpawnGroupList { get; init; } = [];
    }

    /// <summary>The classes of the objects on the map in a PalSchema file.</summary>
    private static class PalMapObject {
        /// <summary>The classes of the objects to pick up.</summary>
        public static class PickupItem {
            /// <summary>The content of an egg in a PalSchema file.</summary>
            public class PalEggData {
                /// <summary>The pal in the egg.</summary>
                public PalMonsterData PalMonsterId { get; init; } = new();
            }

            /// <summary>An egg and its weight in a PalSchema file.</summary>
            public class PalEggLotteryData {
                /// <summary>The egg.</summary>
                public PalEggData PalEggData { get; init; } = new();
                /// <summary>The weight of the egg.</summary>
                public float Weight { get; init; } = 1;
            }
        }

        /// <summary>An egg spawner in a PalSchema file.</summary>
        public class SpawnerPalEgg {
            /// <summary>The eggs.</summary>
            public PickupItem.PalEggLotteryData[] SpawnPalEggLotteryDataArray { get; init; } = [];
            /// <summary>The respawn time in minutes.</summary>
            public float RespawnTimeMinutesObtained { get; init; } = 180;
        }
    }

    /// <summary>A row of the captured cage table in a PalSchema file.</summary>
    private class PalCapturedCageInfoDatabaseRow {
        /// <summary>The name of the cage area.</summary>
        public string FieldName { get; init; } = string.Empty;
        /// <summary>The pal in the cage.</summary>
        public string PalId { get; init; } = string.Empty;
        /// <summary>The weight of the row.</summary>
        public float Weight { get; init; } = 1;
        /// <summary>The lowest level.</summary>
        public int MinLevel { get; init; } = 1;
        /// <summary>The highest level.</summary>
        public int MaxLevel { get; init; } = 1;
    }
}