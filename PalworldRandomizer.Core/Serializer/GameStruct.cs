using CUE4Parse.UE4.Assets.Exports;
using CUE4Parse.UE4.Assets.Exports.Engine;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Assets.Objects.Properties;
using CUE4Parse.Utils;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Contains game data originating from a uasset resource.<br/>
/// Uses dynamically-typed properties with no type safety.<br/>
/// Generic object containing all possible properties.
/// </summary>
public class GameStruct {
    /// <summary>
    /// Constructs an empty object.
    /// </summary>
    public GameStruct() { }

    /// <summary>
    /// Loads data from a uasset path.
    /// </summary>
    public GameStruct(VfsFileProvider fileProvider, string path) {
        var exports = fileProvider.LoadAsset(path);

        // Data Table
        if (exports.First() is UDataTable dataTable) {
            DataTable = dataTable.RowMap.ToDictionary(x => x.Key.Text,
                x => new GameStruct(x.Value.Properties),
                StringComparer.OrdinalIgnoreCase);
            // Blueprint
        } else {
            var mainProperties = exports.FirstOrDefault(x => x.Class!.Name.Text.EndsWith(UnrealNames.ClassSuffix)
                && x.Name.StartsWith(UnrealNames.DefaultObjectPrefix))!.Properties;

            LoadFromAssetProperties(mainProperties);

            var components = exports.Where(x => x.Name.StartsWith(UnrealNames.BlueprintPrefix)
                && x.Name.EndsWith(UnrealNames.GeneratedVariableSuffix));

            foreach (var component in components) {
                Properties.Add(component.Name[..^UnrealNames.GeneratedVariableSuffix.Length],
                    new GameStruct(component.Properties));
            }
        }
    }

    /// <summary>
    /// Loads the properties from an asset's property list.
    /// </summary>
    public GameStruct(List<FPropertyTag> properties) => LoadFromAssetProperties(properties);

    /// <summary>
    /// Creates the properties from a predefined enumerable of key-value pairs.
    /// </summary>
    public GameStruct(IEnumerable<KeyValuePair<string, object?>> properties) =>
        Properties = properties.ToDictionary(StringComparer.OrdinalIgnoreCase);

    /// <summary>
    /// Adds each asset property to <see cref="Properties"/> under its name, converted to a plain value. Names and enums
    /// become strings, with None as <see langword="null"/> and enums without their type prefix. Structs holding
    /// properties become <see cref="GameStruct"/>s, other structs are kept as they are, arrays become enumerables and
    /// object references become the object's name. Any other property type throws.
    /// </summary>
    private void LoadFromAssetProperties(List<FPropertyTag> properties) {
        foreach (var property in properties) {
            Properties.Add(property.Name.Text, PropertyTagToValue(property.Tag));

            static object? PropertyTagToValue(FPropertyTagType? tag) => tag switch {
                NameProperty p => p.Value.IsNone ? null : p.Value.Text,
                EnumProperty p => p.Value.IsNone ? null : p.Value.Text.SubstringAfterLast(':'),
                StrProperty p => p.Value,
                BoolProperty p => p.Value,
                IntProperty p => p.Value,
                FloatProperty p => p.Value,
                DoubleProperty p => p.Value,
                StructProperty p => p.Value is null ? null : p.Value.StructType switch {
                    AbstractPropertyHolder x => new GameStruct(x.Properties),
                    var x => x,
                },
                ArrayProperty p => p.Value?.Properties.Select(PropertyTagToValue),
                ObjectProperty p => p.Value?.Name,
                var x => throw new Exception($"Unhandled property type '{x?.GetType().Name ?? "null"}'"),
            };
        }
    }

    /// <summary>
    /// Try to get a value that might not exist in the properties.<br/>
    /// Used to set default values when they don't exist.
    /// </summary>
    /// <typeparam name="T">The type the output will be converted to.</typeparam>
    /// <param name="key">The property name to get.</param>
    /// <param name="value">The resulting value if it exists, otherwise <see langword="default"/>.</param>
    /// <returns><see langword="true"/> if the key was found, <see langword="false"/> otherwise.</returns>
    public bool PropertyExists<T>(string key, out T value) {
        if (!Properties.TryGetValue(key, out object? obj)) {
            value = default!;
            return false;
        }

        value = (T)obj!;
        return true;
    }

    /// <summary>
    /// Converts Pal spawn sheet data to an enumerable of <see cref="SpawnEntry"/>.
    /// </summary>
    public IEnumerable<SpawnEntry> PalSpawnsToSpawnEntries() => SpawnGroupList.Select(entry =>
        new SpawnEntry {
            Weight = entry.Weight,
            NightOnly = entry.PropertyExists(SpawnerProperties.OnlyTime, out string onlyTime)
                && onlyTime is CharacterNames.Night or CharacterNames.QualifiedNight,
            SpawnList = [.. entry.PalList.Select(spawn => {
                    string characterId =
                        (!spawn.PropertyExists(SpawnerProperties.PalId, out GameStruct palId)
                            || palId.Key == UnrealNames.None ? null : palId.Key)
                        ?? (!spawn.PropertyExists(SpawnerProperties.NPCID, out GameStruct npcId)
                            || npcId.Key == UnrealNames.None ? null : npcId.Key)
                        ?? UnrealNames.RowName;

                    return new SpawnData {
                        Name = characterId,
                        MinLevel = spawn.Level,
                        MaxLevel = spawn.Level_Max,
                        MinCount = spawn.Num,
                        MaxCount = spawn.Num_Max
                    };
                }
            )]
        }
    );

    /// <summary>
    /// Converts Pal egg spawn data to an enumerable of <see cref="SpawnEntry"/>.
    /// </summary>
    public IEnumerable<SpawnEntry> PalEggsToSpawnEntries() => SpawnPalEggLotteryDataArray.Select(entry =>
        new SpawnEntry {
            Weight = Convert.ToInt32(entry.Weight_F * 40),
            SpawnList = [
                new SpawnData {
                    Name = entry.PalEggData.PalMonsterId.Key!
                }
            ]
        }
    );

    /// <summary>
    /// Converts mono human boss spawn data to an enumerable of <see cref="SpawnEntry"/>.
    /// </summary>
    public IEnumerable<SpawnEntry> HumanBossMonoToSpawnEntries() => [new SpawnEntry {
        SpawnList = [..
            ((IEnumerable<GameStruct>)[
                .. (IEnumerable<GameStruct>)(PropertyExists(SpawnerProperties.HumanName, out GameStruct humanName)
                    ? [humanName] : []),
                .. (IEnumerable<GameStruct>)(PropertyExists(SpawnerProperties.OtomoName, out GameStruct otomoName)
                    ? [otomoName] : []),
            ])
            .Where(x => x.Key is not null and not UnrealNames.None)
            .Select(x => new SpawnData {
                Name = x.Key!,
                MinLevel = Level,
                MaxLevel = Level,
            })
        ]
    }];

    /// <summary>
    /// Converts squad human boss spawn data to an enumerable of <see cref="SpawnEntry"/>.
    /// </summary>
    public IEnumerable<SpawnEntry> HumanBossSquadToSpawnEntries() => [..
        ((IEnumerable<GameStruct>)[
                BP_NPCSpawnPointComponent,
                BP_NPCSpawnPointComponent1,
                BP_NPCSpawnPointComponent2,
            ])
        .Select(x =>
            new SpawnEntry {
                SpawnList = [..
                    ((IEnumerable<GameStruct>)[
                        .. (IEnumerable<GameStruct>)(x.PropertyExists(SpawnerProperties.NPCName, out GameStruct npcName)
                            ? [npcName] : []),
                        .. (IEnumerable<GameStruct>)(
                            x.PropertyExists(SpawnerProperties.OtomoName, out GameStruct otomoName)
                                ? [otomoName] : []),
                    ])
                    .Where(y => y.Key is not null and not UnrealNames.None)
                    .Select(z => new SpawnData {
                        Name = z.Key!,
                        MinLevel = x.OverrideLevel,
                        MaxLevel = x.OverrideLevel,
                    })
                ]
            }
        )
    ];

    /// <summary>
    /// Dictionary containing all defined properties.<br/>
    /// Values can be <see cref="GameStruct"/>, primitives, an enumerable for arrays (the list properties turn it into a
    /// <see cref="List{T}"/> of <see cref="GameStruct"/> on first get) or <see langword="null"/>.
    /// </summary>
    public Dictionary<string, object?> Properties { get; set; } = [with(StringComparer.OrdinalIgnoreCase)];
    /// <summary>
    /// Dictionary containing all objects of a data table.
    /// </summary>
    public Dictionary<string, GameStruct> DataTable { get; set; } = null!;
    /// <summary>A Character ID.</summary>
    public string? Key {
        get => (string?)Properties[SpawnerProperties.Key];
        set => Properties[SpawnerProperties.Key] = value;
    }
    /// <summary>Properties: { Key }<br/>Character ID of a pal.</summary>
    public GameStruct PalId {
        get => (GameStruct)Properties[SpawnerProperties.PalId]!;
        set => Properties[SpawnerProperties.PalId] = value;
    }
    /// <summary>Properties: { Key }<br/>Character ID of a human.</summary>
    public GameStruct NPCID {
        get => (GameStruct)Properties[SpawnerProperties.NPCID]!;
        set => Properties[SpawnerProperties.NPCID] = value;
    }
    /// <summary>Minimum level of a character spawn.</summary>
    public int Level {
        get => (int)Properties[SpawnerProperties.Level]!;
        set => Properties[SpawnerProperties.Level] = value;
    }
    /// <summary>Maximum level of a character spawn.</summary>
    public int Level_Max {
        get => (int)Properties[SpawnerProperties.Level_Max]!;
        set => Properties[SpawnerProperties.Level_Max] = value;
    }
    /// <summary>Minimum count of a character spawn.</summary>
    public int Num {
        get => (int)Properties[SpawnerProperties.Num]!;
        set => Properties[SpawnerProperties.Num] = value;
    }
    /// <summary>Maximum count of a character spawn.</summary>
    public int Num_Max {
        get => (int)Properties[SpawnerProperties.Num_Max]!;
        set => Properties[SpawnerProperties.Num_Max] = value;
    }
    /// <summary>Weight of a spawn group.</summary>
    public int Weight {
        get => (int)Properties[SpawnerProperties.Weight]!;
        set => Properties[SpawnerProperties.Weight] = value;
    }
    /// <summary>Time of day restriction (enum).</summary>
    public string OnlyTime {
        get => (string)Properties[SpawnerProperties.OnlyTime]!;
        set => Properties[SpawnerProperties.OnlyTime] = value;
    }
    /// <summary>List of { PalId, NPCID, Level, Level_Max, Num, Num_Max }.</summary>
    public List<GameStruct> PalList {
        get => Properties[SpawnerProperties.PalList]! switch {
            IEnumerable<object?> e => PalList = [.. e.Select(y => (GameStruct)y!)],
            var x => (List<GameStruct>)x,
        };
        set => Properties[SpawnerProperties.PalList] = value;
    }
    /// <summary>List of { Weight, OnlyTime, PalList }.</summary>
    public List<GameStruct> SpawnGroupList {
        get => Properties[SpawnerProperties.SpawnGroupList]! switch {
            IEnumerable<object?> e => SpawnGroupList = [.. e.Select(y => (GameStruct)y!)],
            var x => (List<GameStruct>)x,
        };
        set => Properties[SpawnerProperties.SpawnGroupList] = value;
    }
    /// <summary>Properties: { Key }<br/>Character ID of a pal.</summary>
    public GameStruct PalMonsterId {
        get => (GameStruct)Properties[SpawnerProperties.PalMonsterId]!;
        set => Properties[SpawnerProperties.PalMonsterId] = value;
    }
    /// <summary>Properties: { PalMonsterId }<br/>Character ID of a pal.</summary>
    public GameStruct PalEggData {
        get => (GameStruct)Properties[SpawnerProperties.PalEggData]!;
        set => Properties[SpawnerProperties.PalEggData] = value;
    }
    /// <summary>List of { PalEggData, Weight }.</summary>
    public List<GameStruct> SpawnPalEggLotteryDataArray {
        get => Properties[SpawnerProperties.SpawnPalEggLotteryDataArray]! switch {
            IEnumerable<object?> e => SpawnPalEggLotteryDataArray = [.. e.Select(y => (GameStruct)y!)],
            var x => (List<GameStruct>)x,
        };
        set => Properties[SpawnerProperties.SpawnPalEggLotteryDataArray] = value;
    }
    /// <summary>Respawn time for eggs.</summary>
    public float RespawnTimeMinutesObtained {
        get => (float)Properties[SpawnerProperties.RespawnTimeMinutesObtained]!;
        set => Properties[SpawnerProperties.RespawnTimeMinutesObtained] = value;
    }
    /// <summary>Name of spawn area type.</summary>
    public string FieldName {
        get => (string)Properties[SpawnerProperties.FieldName]!;
        set => Properties[SpawnerProperties.FieldName] = value;
    }
    /// <summary>Character ID of a pal (string).</summary>
    public string PalId_S {
        get => (string)Properties[SpawnerProperties.PalId]!;
        set => Properties[SpawnerProperties.PalId] = value;
    }
    /// <summary>Weight of a character spawn (float).</summary>
    public float Weight_F {
        get => (float)Properties[SpawnerProperties.Weight]!;
        set => Properties[SpawnerProperties.Weight] = value;
    }
    /// <summary>Minimum level of a character spawn.</summary>
    public int MinLevel {
        get => (int)Properties[SpawnerProperties.MinLevel]!;
        set => Properties[SpawnerProperties.MinLevel] = value;
    }
    /// <summary>Maximum level of a character spawn.</summary>
    public int MaxLevel {
        get => (int)Properties[SpawnerProperties.MaxLevel]!;
        set => Properties[SpawnerProperties.MaxLevel] = value;
    }
    /// <summary>Properties: { Key }<br/>Character ID of a human.</summary>
    public GameStruct HumanName {
        get => (GameStruct)Properties[SpawnerProperties.HumanName]!;
        set => Properties[SpawnerProperties.HumanName] = value;
    }
    /// <summary>Properties: { Key }<br/>Character ID of a pal.</summary>
    public GameStruct OtomoName {
        get => (GameStruct)Properties[SpawnerProperties.OtomoName]!;
        set => Properties[SpawnerProperties.OtomoName] = value;
    }
    /// <summary>Main spawn component for human boss groups.</summary>
    public GameStruct BP_NPCSpawnPointComponent {
        get => (GameStruct)Properties[SpawnerProperties.BP_NPCSpawnPointComponent]!;
        set => Properties[SpawnerProperties.BP_NPCSpawnPointComponent] = value;
    }
    /// <summary>Extra spawn component for human boss groups.</summary>
    public GameStruct BP_NPCSpawnPointComponent1 {
        get => (GameStruct)Properties[SpawnerProperties.BP_NPCSpawnPointComponent1]!;
        set => Properties[SpawnerProperties.BP_NPCSpawnPointComponent1] = value;
    }
    /// <summary>Extra spawn component for human boss groups.</summary>
    public GameStruct BP_NPCSpawnPointComponent2 {
        get => (GameStruct)Properties[SpawnerProperties.BP_NPCSpawnPointComponent2]!;
        set => Properties[SpawnerProperties.BP_NPCSpawnPointComponent2] = value;
    }
    /// <summary>Properties: { Key }<br/>Character ID.</summary>
    public GameStruct NPCName {
        get => (GameStruct)Properties[SpawnerProperties.NPCName]!;
        set => Properties[SpawnerProperties.NPCName] = value;
    }
    /// <summary>Level of a character spawn.</summary>
    public int OverrideLevel {
        get => (int)Properties[SpawnerProperties.OverrideLevel]!;
        set => Properties[SpawnerProperties.OverrideLevel] = value;
    }
}