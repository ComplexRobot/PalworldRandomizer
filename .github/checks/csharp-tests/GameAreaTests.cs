using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace CSharpTests;

/// <summary>
/// Tests on the game data of <see cref="Archive"/>. The functions spawners, areas_archive, groups_archive,
/// choices_archive and night_archive of made_up_game_files.py say what the archives hold.
/// </summary>
public abstract class GameAreaTests : MadeUpGameFileTests {
    /// <summary>The boss form of <see cref="MadeUpGameFileTests.Pal"/>.</summary>
    protected const string BossPal = $"BOSS_{Pal}";

    /// <summary>The boss form of the pal that is active at night.</summary>
    protected const string BossNightPal = "BOSS_MadeUpNightPal";

    /// <summary>An overworld area whose characters have no boss form.</summary>
    protected const string PlainArea = "BP_PalSpawner_Sheets_plain.uasset";

    /// <summary>An area with a boss for a word in its name, whose characters are no bosses.</summary>
    protected const string NamedBossArea = "BP_PalSpawner_Sheets_MadeUpBoss.uasset";

    /// <summary>An area in a dungeon.</summary>
    protected const string DungeonArea = "BP_PalSpawner_Sheets_dungeon.uasset";

    /// <summary>An overworld area with a boss.</summary>
    protected const string BossArea = "BP_PalSpawner_Sheets_z_F.uasset";

    /// <summary>The name of the archive that holds the game data.</summary>
    protected virtual string Archive => MadeUpGameFiles.AreasArchive;

    /// <summary>The game data.</summary>
    protected Data Game { get; private set; } = null!;

    /// <summary>
    /// Loads the game data.
    /// </summary>
    [OneTimeSetUp]
    public void LoadGame() => Game = LoadArchive(Archive);

    /// <summary>
    /// Generates the areas with <see cref="Settings"/> and <paramref name="changes"/>.
    /// </summary>
    protected List<AreaData> Generate(params (string Name, object Value)[] changes) =>
        GenerateWith([], changes);

    /// <summary>
    /// Generates the areas with <see cref="Settings"/>, <paramref name="changedMembers"/> and
    /// <paramref name="changes"/>.
    /// </summary>
    protected List<AreaData> GenerateWith(Dictionary<string, string[]> changedMembers,
        params (string Name, object Value)[] changes) =>
        Randomize.GeneratePalSpawns(Game, Settings(changes), changedMembers, false);

    /// <summary>
    /// The default settings with groups of one character and <paramref name="changes"/>.
    /// </summary>
    protected static SettingValues Settings(params (string Name, object Value)[] changes) {
        SettingValues settings = new SettingsMetadata().Defaults();
        string[] groupSizes = [SettingNames.GroupMax, SettingNames.GroupMinBoss, SettingNames.GroupMaxBoss];

        foreach (string name in groupSizes) {
            settings.Set(name, 1);
        }

        foreach ((string name, object value) in changes) {
            settings.Set(name, value);
        }

        return settings;
    }

    /// <summary>
    /// The area of <paramref name="areas"/> with that file name.
    /// </summary>
    protected static AreaData Named(IEnumerable<AreaData> areas, string filename) =>
        areas.Single(area => area.Filename == filename);

    /// <summary>
    /// The names of all characters in <paramref name="area"/>.
    /// </summary>
    protected static IEnumerable<string> Characters(AreaData area) =>
        area.SpawnEntries.SelectMany(entry => entry.SpawnList).Select(spawn => spawn.Name);

    /// <summary>
    /// The names of all characters in the areas of <paramref name="areas"/> that the generation changed.
    /// </summary>
    protected static IEnumerable<string> SpawnedCharacters(IEnumerable<AreaData> areas) =>
        areas.Where(area => area.Modified).SelectMany(Characters).Distinct()
            .Where(name => name != UnrealNames.RowName);
}