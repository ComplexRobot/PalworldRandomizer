using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;

namespace CSharpTests;

/// <summary>
/// Tests on the game data of <see cref="MadeUpGameFiles.AreasArchive"/>. The functions spawners and areas_archive of
/// made_up_game_files.py say what it holds.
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

    /// <summary>The game data.</summary>
    protected Data Game { get; private set; } = null!;

    /// <summary>
    /// Loads the game data.
    /// </summary>
    [OneTimeSetUp]
    public void LoadGame() => Game = LoadArchive(MadeUpGameFiles.AreasArchive);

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
}