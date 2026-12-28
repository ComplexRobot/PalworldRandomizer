using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests on the made-up game files, which all tests of a class share.
/// </summary>
public abstract class MadeUpGameFileTests {
    /// <summary>The first pal, which is active by day.</summary>
    protected const string Pal = "MadeUpPal";

    /// <summary>A human that is on no list of the randomizer.</summary>
    protected const string Human = "MadeUpHuman";

    /// <summary>The name of the spawner of <see cref="FieldArea"/>.</summary>
    protected const string FieldSpawner = "BP_PalSpawner_Sheets_green_A";

    /// <summary>An overworld area.</summary>
    protected const string FieldArea = $"{FieldSpawner}.uasset";

    /// <summary>The cage, without the prefix that its key has.</summary>
    protected const string Cage = "MadeUpField";

    /// <summary>The name of the spawner of <see cref="Egg"/>.</summary>
    protected const string EggSpawner = "bp_palmapobjectspawner_palegg_madeup";

    /// <summary>The egg spawner.</summary>
    protected const string Egg = $"{EggSpawner}.uasset";

    /// <summary>The made-up game files.</summary>
    private protected MadeUpGameFiles Files { get; } = new();

    /// <summary>
    /// Deletes the made-up game files.
    /// </summary>
    [OneTimeTearDown]
    public void DeleteFiles() => Files.Dispose();

    /// <summary>
    /// Loads the game data of the archive with the file name <paramref name="name"/>, whose mapping file has the file
    /// name <paramref name="mappings"/>, and closes the archive. The icons go to the folder of the made-up game files.
    /// </summary>
    protected Data LoadArchive(string name, string mappings = MadeUpGameFiles.Mappings) {
        GameFileLoader loader = new(new FileIconStore(Files.PathOf("Icons")));
        using VfsFileProvider files = loader.Open(() => Files.Open(name), () => Files.Open(mappings), "",
            CancellationToken.None);
        return loader.Load(files);
    }
}