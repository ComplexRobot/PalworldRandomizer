using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests on the game data of <see cref="MadeUpGameFiles.AreasArchive"/>. The functions spawners and areas_archive of
/// made_up_game_files.py say what it holds.
/// </summary>
public abstract class GameAreaTests : MadeUpGameFileTests {
    /// <summary>A pal that is active by day and has a boss form.</summary>
    protected const string Pal = "MadeUpPal";

    /// <summary>The boss form of <see cref="Pal"/>.</summary>
    protected const string BossPal = "BOSS_MadeUpPal";

    /// <summary>The boss form of the pal that is active at night.</summary>
    protected const string BossNightPal = "BOSS_MadeUpNightPal";

    /// <summary>A human that is on no list of the randomizer.</summary>
    protected const string Human = "MadeUpHuman";

    /// <summary>An overworld area.</summary>
    protected const string FieldArea = "BP_PalSpawner_Sheets_green_A.uasset";

    /// <summary>An overworld area whose characters have no boss form.</summary>
    protected const string PlainArea = "BP_PalSpawner_Sheets_plain.uasset";

    /// <summary>An area with a boss for a word in its name, whose characters are no bosses.</summary>
    protected const string NamedBossArea = "BP_PalSpawner_Sheets_MadeUpBoss.uasset";

    /// <summary>An area in a dungeon.</summary>
    protected const string DungeonArea = "BP_PalSpawner_Sheets_dungeon.uasset";

    /// <summary>An overworld area with a boss.</summary>
    protected const string BossArea = "BP_PalSpawner_Sheets_z_F.uasset";

    /// <summary>The cage, without the prefix that its key has.</summary>
    protected const string Cage = "MadeUpField";

    /// <summary>The egg spawner.</summary>
    protected const string Egg = "bp_palmapobjectspawner_palegg_madeup.uasset";

    /// <summary>The game data.</summary>
    protected Data Game { get; private set; } = null!;

    /// <summary>
    /// Loads the game data, with the icons in the folder of the made-up game files.
    /// </summary>
    [OneTimeSetUp]
    public void LoadGame() {
        GameFileLoader loader = new(new FileIconStore(Files.PathOf("Icons")));
        using VfsFileProvider files = loader.Open(() => Files.Open(MadeUpGameFiles.AreasArchive),
            () => Files.Open(MadeUpGameFiles.Mappings), "", CancellationToken.None);
        Game = loader.Load(files);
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
}