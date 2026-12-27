using CUE4Parse.Compression;
using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the state that the game file loader gives each file, whatever is wrong with it, of when it closes the files
/// and of the unpacking of a compressed file.
/// </summary>
public sealed class GameFileStateTests {
    /// <summary>The seed of the changed bytes, so that every run gets the same bytes.</summary>
    private const int _seed = 19;

    /// <summary>The distance in bytes between the places where the mapping file is cut, a prime.</summary>
    private const int _cutDistance = 7;

    /// <summary>The made-up game files.</summary>
    private readonly MadeUpGameFiles _files = new();

    /// <summary>
    /// Deletes the made-up game files.
    /// </summary>
    [OneTimeTearDown]
    public void DeleteFiles() => _files.Dispose();

    /// <summary>
    /// Both files pass, the game version comes from the archive and counts as changed when the saved one is another.
    /// The mapping file is closed at once and the archive with the provider.
    /// </summary>
    [TestCase(MadeUpGameFiles.Archive, MadeUpGameFiles.GameVersion, false)]
    [TestCase("archive_later_version.pak", MadeUpGameFiles.LaterVersion, true)]
    public void ThePairPasses(string name, string version, bool isChanged) {
        GameFileStream archive = _files.Open(name);
        GameFileStream mappings = _files.Open(MadeUpGameFiles.Mappings);

        using (VfsFileProvider files = Open(archive, mappings)) {
            Assert.That((files.GameVersion, files.GameVersionUpdated), Is.EqualTo((version, isChanged)));
            Assert.That((archive.IsClosed, mappings.IsClosed), Is.EqualTo((false, true)));
        }

        Assert.That(archive.IsClosed);
    }

    /// <summary>
    /// The settings file, which the archive holds compressed with Oodle as that of the game does, has every byte again
    /// after the unpacking.
    /// </summary>
    [Test]
    public void ACompressedFileIsUnpackedByteForByte() {
        using VfsFileProvider files = Open(_files.Open(MadeUpGameFiles.Archive), _files.Open(MadeUpGameFiles.Mappings));
        Assert.That(files[GameArchive.ConfigPath].CompressionMethod, Is.EqualTo(CompressionMethod.Oodle));
        Assert.That(files.TrySaveAsset(GameArchive.ConfigPath, out byte[]? settings));
        Assert.That(settings, Is.EqualTo(_files.Bytes(MadeUpGameFiles.Settings)));
    }

    /// <summary>
    /// Each file that is damaged or does not fit the other one gets its state, the game version is there whenever the
    /// archive gave it, and both files are closed.
    /// </summary>
    [TestCase(MadeUpGameFiles.Archive, "mappings_old.usmap",
        GameFileState.Passed, GameFileState.OutOfDate, MadeUpGameFiles.GameVersion)]
    [TestCase("archive_updated.pak", MadeUpGameFiles.Mappings,
        GameFileState.Passed, GameFileState.OutOfDate, MadeUpGameFiles.LaterVersion)]
    [TestCase(MadeUpGameFiles.Archive, "mappings_cut_short.usmap",
        GameFileState.Passed, GameFileState.Unreadable, MadeUpGameFiles.GameVersion)]
    [TestCase(MadeUpGameFiles.Archive, "mappings_damaged.usmap",
        GameFileState.Passed, GameFileState.Unreadable, MadeUpGameFiles.GameVersion)]
    [TestCase("archive_cut_short.pak", MadeUpGameFiles.Mappings,
        GameFileState.Unreadable, GameFileState.NotTested, null)]
    [TestCase("archive_without_settings.pak", MadeUpGameFiles.Mappings,
        GameFileState.Unreadable, GameFileState.NotTested, null)]
    [TestCase("archive_without_version.pak", MadeUpGameFiles.Mappings,
        GameFileState.Unreadable, GameFileState.NotTested, null)]
    [TestCase("archive_damaged_settings.pak", MadeUpGameFiles.Mappings,
        GameFileState.Unreadable, GameFileState.NotTested, null)]
    [TestCase("archive_cut_short.pak", "mappings_damaged.usmap",
        GameFileState.Unreadable, GameFileState.Unreadable, null)]
    [TestCase(MadeUpGameFiles.Mappings, MadeUpGameFiles.Archive,
        GameFileState.Unreadable, GameFileState.Unreadable, null)]
    public void AFaultGivesEachFileItsState(string archiveName, string mappingsName, GameFileState archiveState,
        GameFileState mappingsState, string? version) =>
        AssertRefused(_files.Open(archiveName), _files.Open(mappingsName), archiveState, mappingsState, version);

    /// <summary>
    /// A file that the system does not open is unopened, whichever exception the system gives.
    /// </summary>
    [TestCase(typeof(FileNotFoundException))]
    [TestCase(typeof(UnauthorizedAccessException))]
    [TestCase(typeof(ArgumentException))]
    [TestCase(typeof(NotSupportedException))]
    public void AFileThatTheSystemDoesNotOpenIsUnopened(Type failure) {
        GameFileStream archive = _files.Open(MadeUpGameFiles.Archive);
        GameFileStream mappings = _files.Open(MadeUpGameFiles.Mappings);
        GameFileException refusedArchive = Refusal(Fail, () => mappings);
        GameFileException refusedMappings = Refusal(() => archive, Fail);
        Assert.That(States(refusedArchive), Is.EqualTo((GameFileState.Unopened, GameFileState.NotTested, "")));
        Assert.That(States(refusedMappings),
            Is.EqualTo((GameFileState.Passed, GameFileState.Unopened, MadeUpGameFiles.GameVersion)));
        Assert.That((archive.IsClosed, mappings.IsClosed), Is.EqualTo((true, true)));

        Stream Fail() => throw (Exception)Activator.CreateInstance(failure)!;
    }

    /// <summary>
    /// An archive that the system stops giving is unopened at whichever read it stops, although CUE4Parse drops the
    /// exception. The game version is there when a read after it failed.
    /// </summary>
    [Test]
    public void AnArchiveThatTheSystemStopsGivingIsUnopened() {
        int reads = ReadsOfTheTest();
        List<string?> versions = [];

        for (int i = 1; i <= reads; i++) {
            GameFileStream archive = new(_files.Bytes(MadeUpGameFiles.Archive)) { BeforeRead = FailAt(i) };
            GameFileException refusal = Refusal(() => archive, () => _files.Open(MadeUpGameFiles.Mappings));
            Assert.That((refusal.Archive, refusal.Mappings),
                Is.EqualTo((GameFileState.Unopened, GameFileState.NotTested)), $"Read {i} of {reads} failed.");
            Assert.That(archive.IsClosed);
            versions.Add(refusal.GameVersion);
        }

        Assert.That((versions[0], versions[^1]), Is.EqualTo(((string?)null, MadeUpGameFiles.GameVersion)));
    }

    /// <summary>
    /// A mapping file that the system stops giving is unopened.
    /// </summary>
    [Test]
    public void AMappingFileThatTheSystemStopsGivingIsUnopened() {
        GameFileStream mappings = new(_files.Bytes(MadeUpGameFiles.Mappings)) { BeforeRead = FailAt(1) };
        AssertRefused(_files.Open(MadeUpGameFiles.Archive), mappings, GameFileState.Passed, GameFileState.Unopened,
            MadeUpGameFiles.GameVersion);
    }

    /// <summary>
    /// A file that gives fewer bytes than the system said it has is unopened.
    /// </summary>
    [Test]
    public void AFileThatEndsBeforeItsLengthIsUnopened() {
        GameFileStream archive = new(_files.Bytes(MadeUpGameFiles.Archive)) { MissingBytes = 1 };
        GameFileStream mappings = new(_files.Bytes(MadeUpGameFiles.Mappings)) { MissingBytes = 1 };
        AssertRefused(archive, mappings, GameFileState.Unopened, GameFileState.Unopened, null);
    }

    /// <summary>
    /// A mapping file that was cut short is unreadable wherever it was cut.
    /// </summary>
    [Test]
    public void AMappingFileCutAnywhereIsUnreadable() {
        byte[] bytes = _files.Bytes(MadeUpGameFiles.Mappings);

        for (int i = 0; i < bytes.Length; i += _cutDistance) {
            GameFileException refusal = Refusal(() => _files.Open(MadeUpGameFiles.Archive),
                () => new GameFileStream(bytes[..i]));
            Assert.That(States(refusal),
                Is.EqualTo((GameFileState.Passed, GameFileState.Unreadable, MadeUpGameFiles.GameVersion)),
                $"The mapping file had {i} bytes.");
        }
    }

    /// <summary>
    /// A change of any single byte of the mapping file either leaves a pair that passes or gives the mapping file a
    /// state. No other exception leaves the loader.
    /// </summary>
    [Test]
    public void AChangedByteOfTheMappingFileGivesAState() {
        byte[] bytes = _files.Bytes(MadeUpGameFiles.Mappings);
        Random random = new(_seed);
        IEnumerable<GameFileState> found = bytes.Select((_, place) => MappingsState(Changed(place), place)).Distinct();
        Assert.That(found, Is.EquivalentTo(
            [GameFileState.Passed, GameFileState.Unreadable, GameFileState.OutOfDate]));

        byte[] Changed(int place) {
            byte[] changed = [.. bytes];
            changed[place] ^= (byte)random.Next(1, byte.MaxValue + 1);
            return changed;
        }
    }

    /// <summary>
    /// A stop ends the test at whichever read of the archive it comes, also when the system never ends that read, and
    /// closes both files.
    /// </summary>
    [Test]
    public void AStopEndsTheTestAndClosesBothFiles() {
        int reads = ReadsOfTheTest();

        for (int i = 1; i <= reads; i++) {
            using CancellationTokenSource stop = new();
            GameFileStream archive = new(_files.Bytes(MadeUpGameFiles.Archive)) { BeforeRead = StopAt(i, stop) };
            GameFileStream mappings = _files.Open(MadeUpGameFiles.Mappings);
            Assert.That(() => Loader().Open(() => archive, () => mappings, "", stop.Token),
                Throws.InstanceOf<OperationCanceledException>(), $"The stop came at read {i} of {reads}.");
            Assert.That((archive.IsClosed, mappings.IsClosed), Is.EqualTo((true, true)));
        }
    }

    /// <summary>
    /// What <see cref="GameFileStream.BeforeRead"/> does to fail the read with that number.
    /// </summary>
    private static Func<int, Task> FailAt(int number) =>
        read => read == number ? Task.FromException(new IOException("A made-up failure.")) : Task.CompletedTask;

    /// <summary>
    /// What <see cref="GameFileStream.BeforeRead"/> does to signal <paramref name="stop"/> at the read with that number
    /// and never end the read.
    /// </summary>
    private static Func<int, Task> StopAt(int number, CancellationTokenSource stop) => read => {
        if (read != number) {
            return Task.CompletedTask;
        }

        stop.Cancel();
        return new TaskCompletionSource().Task;
    };

    /// <summary>
    /// The number of reads of the archive in the test of the pair that passes.
    /// </summary>
    private int ReadsOfTheTest() {
        GameFileStream archive = _files.Open(MadeUpGameFiles.Archive);
        Open(archive, _files.Open(MadeUpGameFiles.Mappings)).Dispose();
        return archive.Reads;
    }

    /// <summary>
    /// The state of a mapping file with the bytes, of which that at <paramref name="place"/> was changed.
    /// </summary>
    private GameFileState MappingsState(byte[] mappings, int place) {
        try {
            Open(_files.Open(MadeUpGameFiles.Archive), new(mappings)).Dispose();
            return GameFileState.Passed;
        } catch (GameFileException refusal) {
            Assert.That(refusal.Archive, Is.EqualTo(GameFileState.Passed), $"The byte at {place} was changed.");
            return refusal.Mappings;
        }
    }

    /// <summary>
    /// Asserts that the loader refuses the pair with the states and the game version and closes both files.
    /// </summary>
    private static void AssertRefused(GameFileStream archive, GameFileStream mappings, GameFileState archiveState,
        GameFileState mappingsState, string? version) {
        GameFileException refusal = Refusal(() => archive, () => mappings);
        Assert.That(States(refusal), Is.EqualTo((archiveState, mappingsState, version ?? "")));
        Assert.That((archive.IsClosed, mappings.IsClosed), Is.EqualTo((true, true)));
    }

    /// <summary>
    /// The states of both files and the game version of <paramref name="refusal"/>, empty when it has none.
    /// </summary>
    private static (GameFileState Archive, GameFileState Mappings, string Version) States(GameFileException refusal) =>
        (refusal.Archive, refusal.Mappings, refusal.GameVersion ?? "");

    /// <summary>
    /// The exception with which the loader refuses the pair.
    /// </summary>
    private static GameFileException Refusal(Func<Stream> archive, Func<Stream> mappings) =>
        Assert.Throws<GameFileException>(() => Loader().Open(archive, mappings, "", CancellationToken.None))!;

    /// <summary>
    /// Opens the pair with the game version of the archive as the saved one.
    /// </summary>
    private static VfsFileProvider Open(GameFileStream archive, GameFileStream mappings) =>
        Loader().Open(() => archive, () => mappings, MadeUpGameFiles.GameVersion, CancellationToken.None);

    /// <summary>
    /// A loader whose icon store is a folder that nothing creates, because opening writes nothing.
    /// </summary>
    private static GameFileLoader Loader() =>
        new(new FileIconStore(Path.Combine(Path.GetTempPath(), Path.GetRandomFileName())));
}