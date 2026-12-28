using NUnit.Framework;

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
}