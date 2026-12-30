using System.Collections.Concurrent;
using System.Text.Json;
using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the requests of the page to test and load the game files, on the made-up game files. They start before the
/// other classes, because one of them takes the longest of all tests.
/// </summary>
[Order(1)]
[Parallelizable(ParallelScope.All)]
[FixtureLifeCycle(LifeCycle.InstancePerTestCase)]
public sealed class GameDataRequestsTests : MadeUpGameFileTests {
    /// <summary>The time in which each state has to come and each file has to close.</summary>
    private static readonly TimeSpan _limit = TimeSpan.FromSeconds(10);

    /// <summary>The number of objects that share the loadings of the longest test, each one after the other.</summary>
    private const int _loaderCount = 4;

    /// <summary>The names of the files with the symbols of the game that each loading saves.</summary>
    private static readonly IEnumerable<string> _symbols =
        [.. MadeUpGameFiles.ElementIcons, .. MadeUpGameFiles.WorkIcons, MadeUpGameFiles.AlphaIcon,
            MadeUpGameFiles.NightIcon];

    /// <summary>The folder of the icons of the present test.</summary>
    private string _icons = "";

    /// <summary>The states that the present test has not taken yet.</summary>
    private BlockingCollection<string> _states = [];

    /// <summary>The object that the present test asks.</summary>
    private GameDataRequests _requests = null!;

    /// <summary>
    /// Makes a new object with a new folder for its icons.
    /// </summary>
    [SetUp]
    public void MakeRequests() {
        _icons = Directory.CreateTempSubdirectory().FullName;
        _states = [];
        _requests = new(new GameFileLoader(new FileIconStore(_icons)));
        _requests.StateChanged += _states.Add;
    }

    /// <summary>
    /// Deletes the icons, and fails when the test left a state untaken.
    /// </summary>
    [TearDown]
    public void DeleteIcons() {
        Directory.Delete(_icons, true);
        Assert.That(_states, Is.Empty);
        _states.Dispose();
    }

    /// <summary>
    /// A pair that passes gives the states up to Ready and then the game data, which can be used after both files are
    /// closed, and the icons.
    /// </summary>
    [Test]
    public void APairThatPassesGivesTheGameData() {
        GameFileStream archive = Files.Open(MadeUpGameFiles.Archive);
        GameFileStream mappings = Files.Open(MadeUpGameFiles.Mappings);
        _requests.Load(1, "", () => archive, () => mappings);
        AssertReady(1);
        GameFileStream.AssertClosed(archive, mappings);
        Data data = _requests.GameData!;
        Assert.That(data.PalList, Is.EqualTo([Pal]));
        Assert.That((data.PalName[Pal], data.PalName[Human]), Is.EqualTo((EnglishPal, EnglishHuman)));
        Assert.That(data.PalData[Pal].HP, Is.EqualTo(70));
        Assert.That(data.AreaDataCopy().Select(area => (area.Filename, area.MinLevel, area.MaxLevel)),
            Is.EquivalentTo([(FieldArea, 5, 7), (Cage, 3, 4), (Egg, 1, 1)]));
        Assert.That(data.AreaData[Egg].SpawnEntries[0].SpawnList[0].Name, Is.EqualTo(Pal));
        Assert.That(IconNames(), Is.EquivalentTo(["T_CommonHuman_icon_normal.png", "T_MadeUpPal.png",
            "T_icon_unknown.png", MadeUpGameFiles.WeaponIcon, .. _symbols]));
    }

    /// <summary>
    /// The state Ready is one line that ends with the lists of the game that was loaded.
    /// </summary>
    [Test]
    public void TheLastStateHoldsTheListsOfTheGame() {
        LoadPassing(1);
        AssertTesting(1);
        AssertLoading(1);
        string state = NextState();
        string lists = JsonSerializer.Serialize(new GameLists(_requests.GameData!));
        Assert.That(state, Is.EqualTo($"{StateLine.ReadyStart(1)}{lists}}}").And.Not.Contain('\n'));
    }

    /// <summary>
    /// A pair that does not pass gives the state of each file, the game version, or null for a version that the archive
    /// did not give, and the text of the exception with its cause.
    /// </summary>
    [TestCase(MadeUpGameFiles.UpdatedArchive, GameFileState.Passed, GameFileState.OutOfDate,
        MadeUpGameFiles.LaterVersion, " ---> ")]
    [TestCase(MadeUpGameFiles.CutShortArchive, GameFileState.Unreadable, GameFileState.NotTested, null,
        "The archive holds nothing that can be mounted.")]
    public void APairThatDoesNotPassIsRefused(string name, GameFileState archive, GameFileState mappings,
        string? version, string cause) {
        _requests.Load(1, "", () => Files.Open(name), () => Files.Open(MadeUpGameFiles.Mappings));
        AssertTesting(1);
        AssertRefused(archive, mappings, version, cause);
        Assert.That(_requests.GameData, Is.Null);
    }

    /// <summary>
    /// A file that does not open gives the state Unopened.
    /// </summary>
    [Test]
    public void AFileThatDoesNotOpenIsRefused() {
        _requests.Load(1, "", () => throw new FileNotFoundException("A made-up gap."),
            () => Files.Open(MadeUpGameFiles.Mappings));
        AssertTesting(1);
        AssertRefused(GameFileState.Unopened, GameFileState.NotTested, null, "A made-up gap.");
    }

    /// <summary>
    /// The error of a refusal names the failure of each file.
    /// </summary>
    [Test]
    public void ARefusalNamesTheFailureOfEachFile() {
        _requests.Load(1, "", () => throw new IOException("A made-up failure of the archive."),
            () => throw new IOException("A made-up failure of the mapping file."));
        AssertTesting(1);
        AssertRefused(GameFileState.Unopened, GameFileState.Unopened, null,
            "A made-up failure of the archive.", "A made-up failure of the mapping file.");
    }

    /// <summary>
    /// A mapping file that opens but whose bytes the system denies gives the state Unopened.
    /// </summary>
    [Test]
    public void AMappingFileWhoseReadIsDeniedIsRefused() {
        GameFileStream mappings = new(Files.Bytes(MadeUpGameFiles.Mappings)) {
            BeforeRead = _ => Task.FromException(new UnauthorizedAccessException("A made-up refusal.")),
        };
        _requests.Load(1, "", () => Files.Open(MadeUpGameFiles.Archive), () => mappings);
        AssertTesting(1);
        AssertRefused(GameFileState.Passed, GameFileState.Unopened, MadeUpGameFiles.GameVersion,
            "A made-up refusal.");
        Assert.That(mappings.IsClosed);
    }

    /// <summary>
    /// Icons that the system does not save leave the loading as it is. Each loading tells the first of them and no
    /// other one, and the icons of another folder are saved.
    /// </summary>
    [Test]
    public void IconsThatAreNotSavedDoNotEndTheLoading() {
        string blocked = Path.Combine(_icons, "PalIcon");
        File.WriteAllText(blocked, "");
        List<Exception> lost = [];
        _requests.IconLost += lost.Add;
        LoadPassing(1);
        AssertReady(1);
        Assert.That(lost, Has.Count.EqualTo(1));
        Assert.That(lost[0].Message, Does.Contain(blocked));
        Assert.That(IconNames(), Is.EquivalentTo(["PalIcon", MadeUpGameFiles.WeaponIcon, .. _symbols]));
        LoadPassing(2);
        AssertReady(2);
        Assert.That(lost, Has.Count.EqualTo(2));
    }

    /// <summary>
    /// Each loading of an archive that lacks pictures, words or other things for the lists tells so once and still ends
    /// well, and a loading of one that has them all tells nothing.
    /// </summary>
    [TestCase(MadeUpGameFiles.BrokenIconsArchive)]
    [TestCase(MadeUpGameFiles.IconRowsWithoutColumnArchive)]
    [TestCase(MadeUpGameFiles.IconTableWithoutPathsArchive)]
    [TestCase(MadeUpGameFiles.BrokenListsArchive)]
    public void EachLoadingTellsOnceOfWhatCannotBeRead(string archive) {
        List<string> texts = [];
        _requests.ContentMissing += texts.Add;
        LoadPassing(1);
        AssertReady(1);
        Assert.That(texts, Is.Empty);

        for (int request = 2; request <= 3; request++) {
            _requests.Load(request, "", () => Files.Open(archive),
                () => Files.Open(MadeUpGameFiles.Mappings));
            AssertReady(request);
            Assert.That(texts, Has.Count.EqualTo(request - 1));
            Assert.That(texts[^1], Is.EqualTo(_requests.GameData!.FaultText));
        }
    }

    /// <summary>
    /// A loading that meets a missing table or a table with a row that it cannot read tells its error on one line,
    /// closes both files and leaves the game data of the loading before it.
    /// </summary>
    [TestCase(MadeUpGameFiles.ArchiveWithoutCages, "DT_CapturedCagePal")]
    [TestCase("archive_updated_cages.pak", "MadeUpCage: Unknown property")]
    public void ALoadingThatFailsKeepsTheGameDataBefore(string name, string cause) {
        LoadPassing(1);
        AssertReady(1);
        Data? before = _requests.GameData;
        GameFileStream archive = Files.Open(name);
        GameFileStream mappings = Files.Open(MadeUpGameFiles.Mappings);
        _requests.Load(2, MadeUpGameFiles.GameVersion, () => archive, () => mappings);
        AssertTesting(2);
        AssertLoading(2);
        AssertLoadingFailed(2, cause);
        GameFileStream.AssertClosed(archive, mappings);
        Assert.That(before, Is.Not.Null);
        Assert.That(_requests.GameData, Is.SameAs(before));
    }

    /// <summary>
    /// An archive that the system stops giving at any read of the loading ends it with an error that names the failure,
    /// although CUE4Parse drops the exceptions of some reads.
    /// </summary>
    [Test]
    public void AnArchiveThatStopsDuringTheLoadingFailsIt() {
        int reads = 0;
        GameFileStream passing = OpenForLoading(read => {
            reads = read;
            return Task.CompletedTask;
        });
        _requests.Load(0, "", () => passing, () => Files.Open(MadeUpGameFiles.Mappings));
        AssertReady(0);
        Assert.That(reads, Is.Positive);
        _ = Parallel.For(1, _loaderCount + 1, first => {
            using GameDataRequestsTests loader = new();
            loader.MakeRequests();

            for (int i = first; i <= reads; i += _loaderCount) {
                loader.AssertLoadingFailsAt(i);
            }

            loader.DeleteIcons();
        });
    }

    /// <summary>
    /// A new request ends the work on the earlier one during its test or its loading, also when a read of the system
    /// never ends. The earlier one tells no state after that, and its archive is closed before the new one opens a
    /// file.
    /// </summary>
    [TestCase(false)]
    [TestCase(true)]
    public void ANewRequestSilencesTheEarlierOne(bool isLoading) {
        GameFileStream earlier = LoadHanging(isLoading);
        bool? wasClosed = null;
        _requests.Load(2, "", () => Files.Open(MadeUpGameFiles.Archive), () => {
            wasClosed = earlier.IsClosed;
            return Files.Open(MadeUpGameFiles.Mappings);
        });
        AssertReady(2);
        Assert.That(wasClosed, Is.True);
    }

    /// <summary>
    /// Stop ends the work on its request during the test or the loading without a further state, and a later request
    /// works.
    /// </summary>
    [TestCase(false)]
    [TestCase(true)]
    public void StopSilencesItsRequest(bool isLoading) {
        GameFileStream stopped = LoadHanging(isLoading);
        _requests.Stop(1);
        AssertCloses(stopped);
        Assert.That(_requests.GameData, Is.Null);
        LoadPassing(2);
        AssertReady(2);
    }

    /// <summary>
    /// Stop does nothing for a request that has ended, neither to its game data nor to the request after it.
    /// </summary>
    [Test]
    public void StopLeavesAnEndedRequestAlone() {
        LoadPassing(1);
        AssertReady(1);
        _requests.Stop(1);
        Assert.That(_requests.GameData, Is.Not.Null);
        TaskCompletionSource release = new();
        GameFileStream archive = OpenForLoading(_ => release.Task);
        _requests.Load(2, "", () => archive, () => Files.Open(MadeUpGameFiles.Mappings));
        AssertTesting(2);
        AssertLoading(2);
        _requests.Stop(1);
        release.SetResult();
        Assert.That(NextState(), Does.StartWith(StateLine.ReadyStart(2)));
    }

    /// <summary>
    /// A new request does not wait for a file that the system takes long to open, and such a file is closed once it
    /// opened.
    /// </summary>
    [Test]
    public void ANewRequestDoesNotWaitForAFileToOpen() {
        using ManualResetEventSlim opening = new();
        using ManualResetEventSlim release = new();
        GameFileStream late = Files.Open(MadeUpGameFiles.Archive);
        _requests.Load(1, "", () => {
            opening.Set();
            release.Wait();
            return late;
        }, () => Files.Open(MadeUpGameFiles.Mappings));
        AssertTesting(1);
        Assert.That(opening.Wait(_limit));
        LoadPassing(2);
        AssertReady(2);
        Assert.That(late.IsClosed, Is.False);
        release.Set();
        AssertCloses(late);
    }

    /// <summary>
    /// Asks for the pair that passes.
    /// </summary>
    private void LoadPassing(int request) => _requests.Load(request, "",
        () => Files.Open(MadeUpGameFiles.Archive), () => Files.Open(MadeUpGameFiles.Mappings));

    /// <summary>
    /// Asks with the number 1 for a pair whose archive never ends a read, the first one of the test or of the loading,
    /// takes the states before that read, waits for the read and returns the archive.
    /// </summary>
    private GameFileStream LoadHanging(bool isLoading) {
        using ManualResetEventSlim reading = new();

        Task Hang() {
            reading.Set();
            return new TaskCompletionSource().Task;
        }

        GameFileStream archive = isLoading
            ? OpenForLoading(_ => Hang())
            : new(Files.Bytes(MadeUpGameFiles.Archive)) { BeforeRead = _ => Hang() };
        _requests.Load(1, "", () => archive, () => Files.Open(MadeUpGameFiles.Mappings));
        AssertTesting(1);

        if (isLoading) {
            AssertLoading(1);
        }

        Assert.That(reading.Wait(_limit));
        return archive;
    }

    /// <summary>
    /// The archive that passes, which does <paramref name="duringLoading"/> before each read of the loading, with the
    /// number of that read counted from 1.
    /// </summary>
    private GameFileStream OpenForLoading(Func<int, Task> duringLoading) {
        bool isLoading = false;
        int reads = 0;
        _requests.StateChanged += state => isLoading = Kind(state) == "Loading";
        return new(Files.Bytes(MadeUpGameFiles.Archive)) {
            BeforeRead = _ => isLoading ? duringLoading(++reads) : Task.CompletedTask,
        };
    }

    /// <summary>
    /// The names of all files in the folder of the icons.
    /// </summary>
    private IEnumerable<string?> IconNames() =>
        Directory.GetFiles(_icons, "*", SearchOption.AllDirectories).Select(Path.GetFileName);

    /// <summary>
    /// Waits until <paramref name="file"/> is closed, or fails when that does not happen in time.
    /// </summary>
    private static void AssertCloses(GameFileStream file) =>
        Assert.That(() => file.IsClosed, Is.True.After((int)_limit.TotalMilliseconds, 10));

    /// <summary>
    /// Asks with the number <paramref name="read"/> for a pair whose archive fails at that read of the loading, and
    /// takes the states of the request.
    /// </summary>
    private void AssertLoadingFailsAt(int read) {
        GameFileStream archive = OpenForLoading(GameFileStream.FailAt(read));
        _requests.Load(read, "", () => archive, () => Files.Open(MadeUpGameFiles.Mappings));
        AssertTesting(read);
        AssertLoading(read);
        AssertLoadingFailed(read, "A made-up failure.");
        Assert.That(archive.IsClosed);
    }

    /// <summary>
    /// Takes the states of a request whose pair passes.
    /// </summary>
    private void AssertReady(int request) {
        AssertTesting(request);
        AssertLoading(request);
        Assert.That(NextState(), Does.StartWith(StateLine.ReadyStart(request)));
    }

    /// <summary>
    /// Takes the state Testing.
    /// </summary>
    private void AssertTesting(int request) =>
        Assert.That(NextState(), Is.EqualTo(StateLine.Testing(request)));

    /// <summary>
    /// Takes the state Loading.
    /// </summary>
    private void AssertLoading(int request) =>
        Assert.That(NextState(), Is.EqualTo(StateLine.Loading(request)));

    /// <summary>
    /// Takes the state Refused of the request 1, which has to stand on one line, give the states and the game version
    /// and name each of <paramref name="causes"/> in its error, its last field.
    /// </summary>
    private void AssertRefused(GameFileState archive, GameFileState mappings, string? version,
        params string[] causes) {
        string state = NextState();
        using var json = JsonDocument.Parse(state);
        string? error = json.RootElement.GetProperty("Error").GetString();
        Assert.That(state,
            Does.StartWith(StateLine.RefusedStart(1, archive, mappings, version)).And.Not.Contain('\n'));
        Assert.That(causes.Where(cause => error?.Contains(cause, StringComparison.Ordinal) != true), Is.Empty,
            $"The error is {error}");
    }

    /// <summary>
    /// Takes the state LoadingFailed, which has to stand on one line and name <paramref name="cause"/> in its error.
    /// </summary>
    private void AssertLoadingFailed(int request, string cause) {
        string state = NextState();
        using var json = JsonDocument.Parse(state);
        JsonElement root = json.RootElement;
        Assert.That(state, Does.Not.Contain('\n'));
        Assert.That(root.EnumerateObject().Select(property => property.Name),
            Is.EqualTo(["Kind", "Request", "GameVersion", "Error"]));
        Assert.That((Kind(state), root.GetProperty("Request").GetInt32(), root.GetProperty("GameVersion").GetString()),
            Is.EqualTo(("LoadingFailed", request, MadeUpGameFiles.GameVersion)));
        Assert.That(root.GetProperty("Error").GetString(), Does.Contain(cause));
    }

    /// <summary>
    /// The kind of the state.
    /// </summary>
    private static string? Kind(string state) {
        using var json = JsonDocument.Parse(state);
        return json.RootElement.GetProperty("Kind").GetString();
    }

    /// <summary>
    /// Takes the next state, or fails when none comes in time.
    /// </summary>
    private string NextState() {
        Assert.That(_states.TryTake(out string? state, _limit), "No state came in time.");
        return state!;
    }
}