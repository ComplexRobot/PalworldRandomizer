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

    /// <summary>The English name of <see cref="Pal"/>.</summary>
    protected const string EnglishPal = "Made-up Pal";

    /// <summary>The German name of <see cref="Pal"/>.</summary>
    protected const string GermanPal = "Erfundenes Pal";

    /// <summary>The Japanese name of <see cref="Pal"/>.</summary>
    protected const string JapanesePal = "架空のパル";

    /// <summary>The second pal, which is active at night and has no element type.</summary>
    protected const string NightPal = "MadeUpNightPal";

    /// <summary>A pal that is active by day, the third one where the pals have numbers.</summary>
    protected const string PlainPal = "MadeUpPlainPal";

    /// <summary>A human that is on no list of the randomizer.</summary>
    protected const string Human = "MadeUpHuman";

    /// <summary>The English name of <see cref="Human"/>.</summary>
    protected const string EnglishHuman = "Made-up Human";

    /// <summary>The Japanese name of <see cref="Human"/>.</summary>
    protected const string JapaneseHuman = "架空の人間";

    /// <summary>A human of a tower boss without a name.</summary>
    protected const string TowerHuman = "MadeUpTowerBoss";

    /// <summary>A human of a tower boss whose name the app holds.</summary>
    protected const string NamedTowerHuman = "SnowBoss";

    /// <summary>The name that the app holds for <see cref="NamedTowerHuman"/>.</summary>
    protected const string TowerHumanName = "Victor";

    /// <summary>The name of the spawner of <see cref="FieldArea"/>.</summary>
    protected const string FieldSpawner = "BP_PalSpawner_Sheets_green_A";

    /// <summary>An overworld area.</summary>
    protected const string FieldArea = $"{FieldSpawner}.uasset";

    /// <summary>The cage, without the prefix that its key has.</summary>
    protected const string Cage = "MadeUpField";

    /// <summary>The key of the cage.</summary>
    protected const string CageKey = $"Cage:{Cage}";

    /// <summary>The name of the spawner of <see cref="Egg"/>.</summary>
    protected const string EggSpawner = "bp_palmapobjectspawner_palegg_madeup";

    /// <summary>The egg spawner.</summary>
    protected const string Egg = $"{EggSpawner}.uasset";

    /// <summary>The folder of the icons among the made-up game files.</summary>
    protected const string IconFolder = "Icons";

    /// <summary>The made-up game files.</summary>
    private protected MadeUpGameFiles Files { get; } = new();

    /// <summary>
    /// Deletes the made-up game files.
    /// </summary>
    [OneTimeTearDown]
    public void DeleteFiles() => Files.Dispose();

    /// <summary>
    /// Loads the game data of the archive with the file name <paramref name="name"/>, whose mapping file has the file
    /// name <paramref name="mappings"/>, and closes the archive. The icons go to <see cref="IconFolder"/>.
    /// </summary>
    protected Data LoadArchive(string name, string mappings = MadeUpGameFiles.Mappings) {
        GameFileLoader loader = new(new FileIconStore(Files.PathOf(IconFolder)));
        using VfsFileProvider files = loader.Open(() => Files.Open(name), () => Files.Open(mappings), "",
            CancellationToken.None);
        return loader.Load(files);
    }

    /// <summary>
    /// The character with the <paramref name="symbol"/> in <paramref name="lists"/>.
    /// </summary>
    protected static GameLists.Character CharacterIn(GameLists lists, string symbol) =>
        lists.Characters.Single(character => character.Symbol == symbol);

    /// <summary>
    /// The names of the kinds of work suitability of the <paramref name="character"/>. The lowest bit stands for the
    /// first kind.
    /// </summary>
    protected static IEnumerable<string> WorkOf(GameLists lists, GameLists.Character character) =>
        lists.WorkKinds.Index().Where(kind => (character.Work >> kind.Index & 1) == 1).Select(kind => kind.Item.Name);
}