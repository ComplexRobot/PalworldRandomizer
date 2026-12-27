using System.Collections.Concurrent;
using System.Text.Json;
using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the requests of the page to test and load the game files, on the made-up game files.
/// </summary>
public sealed class GameDataRequestsTests {
    /// <summary>The time in which each state has to come and each file has to close.</summary>
    private static readonly TimeSpan _limit = TimeSpan.FromSeconds(10);

    /// <summary>The made-up game files.</summary>
    private readonly MadeUpGameFiles _files = new();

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
    /// Deletes the made-up game files.
    /// </summary>
    [OneTimeTearDown]
    public void DeleteFiles() => _files.Dispose();

    /// <summary>
    /// A pair that passes gives the states up to Ready and then the game data, which can be used after both files are
    /// closed, and the icons.
    /// </summary>
    [Test]
    public void APairThatPassesGivesTheGameData() {
        GameFileStream archive = _files.Open(MadeUpGameFiles.Archive);
        GameFileStream mappings = _files.Open(MadeUpGameFiles.Mappings);
        _requests.Load(1, "", () => archive, () => mappings);
        AssertReady(1);
        Assert.That((archive.IsClosed, mappings.IsClosed), Is.EqualTo((true, true)));
        Data data = _requests.GameData!;
        Assert.That(data.PalList, Is.EqualTo(["MadeUpPal"]));
        Assert.That((data.PalName["MadeUpPal"], data.PalName["MadeUpHuman"]),
            Is.EqualTo(("Made-up Pal", "Made-up Human")));
        Assert.That(data.PalData["MadeUpPal"].HP, Is.EqualTo(70));
        Assert.That(data.AreaDataCopy().Select(area => (area.Filename, area.MinLevel, area.MaxLevel)),
            Is.EquivalentTo([("BP_PalSpawner_Sheets_green_A.uasset", 5, 7), ("MadeUpField", 3, 4),
                ("bp_palmapobjectspawner_palegg_madeup.uasset", 1, 1)]));
        Assert.That(data.AreaData[data.FirstEgg].SpawnEntries[0].SpawnList[0].Name, Is.EqualTo("MadeUpPal"));
        Assert.That(Directory.GetFiles(_icons, "*", SearchOption.AllDirectories).Select(Path.GetFileName),
            Is.EquivalentTo(["T_CommonHuman_icon_normal.png", "T_MadeUpPal.png", "T_icon_unknown.png",
                "T_itemicon_Weapon_Bat.png"]));
    }

    /// <summary>
    /// A pair that does not pass gives the state of each file, the game version, or null for a version that the archive
    /// did not give, and the text of the exception with its cause.
    /// </summary>
    [TestCase("archive_updated.pak", MadeUpGameFiles.Mappings,
        """{"Kind":"Refused","Request":1,"Archive":"Passed","Mappings":"OutOfDate","GameVersion":"1.2.4.5",""",
        " ---> ")]
    [TestCase("archive_cut_short.pak", MadeUpGameFiles.Mappings,
        """{"Kind":"Refused","Request":1,"Archive":"Unreadable","Mappings":"NotTested","GameVersion":null,""",
        "The archive holds nothing that can be mounted.")]
    public void APairThatDoesNotPassIsRefused(string archive, string mappings, string state, string cause) {
        _requests.Load(1, "", () => _files.Open(archive), () => _files.Open(mappings));
        AssertTesting(1);
        AssertRefused(state, cause);
        Assert.That(_requests.GameData, Is.Null);
    }

    /// <summary>
    /// A file that does not open gives the state Unopened.
    /// </summary>
    [Test]
    public void AFileThatDoesNotOpenIsRefused() {
        _requests.Load(1, "", () => throw new FileNotFoundException("A made-up gap."),
            () => _files.Open(MadeUpGameFiles.Mappings));
        AssertTesting(1);
        AssertRefused(
            """{"Kind":"Refused","Request":1,"Archive":"Unopened","Mappings":"NotTested","GameVersion":null,""",
            "A made-up gap.");
    }

    /// <summary>
    /// The error of a refusal names the failure of each file.
    /// </summary>
    [Test]
    public void ARefusalNamesTheFailureOfEachFile() {
        _requests.Load(1, "", () => throw new IOException("A made-up failure of the archive."),
            () => throw new IOException("A made-up failure of the mapping file."));
        AssertTesting(1);
        AssertRefused(
            """{"Kind":"Refused","Request":1,"Archive":"Unopened","Mappings":"Unopened","GameVersion":null,""",
            "A made-up failure of the archive.", "A made-up failure of the mapping file.");
    }

    /// <summary>
    /// A mapping file that opens but whose bytes the system denies gives the state Unopened.
    /// </summary>
    [Test]
    public void AMappingFileWhoseReadIsDeniedIsRefused() {
        GameFileStream mappings = new(_files.Bytes(MadeUpGameFiles.Mappings)) {
            BeforeRead = _ => Task.FromException(new UnauthorizedAccessException("A made-up refusal.")),
        };
        _requests.Load(1, "", () => _files.Open(MadeUpGameFiles.Archive), () => mappings);
        AssertTesting(1);
        AssertRefused(
            """{"Kind":"Refused","Request":1,"Archive":"Passed","Mappings":"Unopened","GameVersion":"1.2.3.4",""",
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
        Assert.That(Directory.GetFiles(_icons, "*", SearchOption.AllDirectories).Select(Path.GetFileName),
            Is.EquivalentTo(["PalIcon", "T_itemicon_Weapon_Bat.png"]));
        LoadPassing(2);
        AssertReady(2);
        Assert.That(lost, Has.Count.EqualTo(2));
    }

    /// <summary>
    /// A loading that meets a missing table or a table with a row that it cannot read tells its error on one line,
    /// closes both files and leaves the game data of the loading before it.
    /// </summary>
    [TestCase("archive_without_cages.pak", "DT_CapturedCagePal")]
    [TestCase("archive_updated_cages.pak", "MadeUpCage: Unknown property")]
    public void ALoadingThatFailsKeepsTheGameDataBefore(string name, string cause) {
        LoadPassing(1);
        AssertReady(1);
        Data? before = _requests.GameData;
        GameFileStream archive = _files.Open(name);
        GameFileStream mappings = _files.Open(MadeUpGameFiles.Mappings);
        _requests.Load(2, MadeUpGameFiles.GameVersion, () => archive, () => mappings);
        AssertTesting(2);
        AssertLoading(2);
        AssertLoadingFailed(2, cause);
        Assert.That((archive.IsClosed, mappings.IsClosed), Is.EqualTo((true, true)));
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
        _requests.Load(0, "", () => passing, () => _files.Open(MadeUpGameFiles.Mappings));
        AssertReady(0);
        Assert.That(reads, Is.Positive);

        for (int i = 1; i <= reads; i++) {
            int failing = i;
            GameFileStream archive = OpenForLoading(read => read == failing
                ? Task.FromException(new IOException("A made-up failure."))
                : Task.CompletedTask);
            _requests.Load(i, "", () => archive, () => _files.Open(MadeUpGameFiles.Mappings));
            AssertTesting(i);
            AssertLoading(i);
            AssertLoadingFailed(i, "A made-up failure.");
            Assert.That(archive.IsClosed);
        }
    }

    /// <summary>
    /// A new request ends the work on the earlier one during its test or its loading, also when a read of the system
    /// never ends. The earlier one tells no state after that, and its archive is closed before the new one opens a
    /// file.
    /// </summary>
    [TestCase(false)]
    [TestCase(true)]
    public void ANewRequestSilencesTheEarlierOne(bool isLoading) {
        GameFileStream earlier = LoadHanging(1, isLoading);
        bool? wasClosed = null;
        _requests.Load(2, "", () => _files.Open(MadeUpGameFiles.Archive), () => {
            wasClosed = earlier.IsClosed;
            return _files.Open(MadeUpGameFiles.Mappings);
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
        GameFileStream stopped = LoadHanging(1, isLoading);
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
        _requests.Load(2, "", () => archive, () => _files.Open(MadeUpGameFiles.Mappings));
        AssertTesting(2);
        AssertLoading(2);
        _requests.Stop(1);
        release.SetResult();
        Assert.That(NextState(), Is.EqualTo("""{"Kind":"Ready","Request":2,"GameVersion":"1.2.3.4"}"""));
    }

    /// <summary>
    /// A new request does not wait for a file that the system takes long to open, and such a file is closed once it
    /// opened.
    /// </summary>
    [Test]
    public void ANewRequestDoesNotWaitForAFileToOpen() {
        using ManualResetEventSlim opening = new();
        using ManualResetEventSlim release = new();
        GameFileStream late = _files.Open(MadeUpGameFiles.Archive);
        _requests.Load(1, "", () => {
            opening.Set();
            release.Wait();
            return late;
        }, () => _files.Open(MadeUpGameFiles.Mappings));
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
        () => _files.Open(MadeUpGameFiles.Archive), () => _files.Open(MadeUpGameFiles.Mappings));

    /// <summary>
    /// Asks for a pair whose archive never ends a read, the first one of the test or of the loading, takes the states
    /// before that read, waits for the read and returns the archive.
    /// </summary>
    private GameFileStream LoadHanging(int request, bool isLoading) {
        using ManualResetEventSlim reading = new();

        Task Hang() {
            reading.Set();
            return new TaskCompletionSource().Task;
        }

        GameFileStream archive = isLoading
            ? OpenForLoading(_ => Hang())
            : new(_files.Bytes(MadeUpGameFiles.Archive)) { BeforeRead = _ => Hang() };
        _requests.Load(request, "", () => archive, () => _files.Open(MadeUpGameFiles.Mappings));
        AssertTesting(request);

        if (isLoading) {
            AssertLoading(request);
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
        return new(_files.Bytes(MadeUpGameFiles.Archive)) {
            BeforeRead = _ => isLoading ? duringLoading(++reads) : Task.CompletedTask,
        };
    }

    /// <summary>
    /// Waits until <paramref name="file"/> is closed, or fails when that does not happen in time.
    /// </summary>
    private static void AssertCloses(GameFileStream file) =>
        Assert.That(() => file.IsClosed, Is.True.After((int)_limit.TotalMilliseconds, 10));

    /// <summary>
    /// Takes the states of a request whose pair passes.
    /// </summary>
    private void AssertReady(int request) {
        AssertTesting(request);
        AssertLoading(request);
        Assert.That(NextState(), Is.EqualTo($$"""{"Kind":"Ready","Request":{{request}},"GameVersion":"1.2.3.4"}"""));
    }

    /// <summary>
    /// Takes the state Testing.
    /// </summary>
    private void AssertTesting(int request) =>
        Assert.That(NextState(), Is.EqualTo($$"""{"Kind":"Testing","Request":{{request}}}"""));

    /// <summary>
    /// Takes the state Loading.
    /// </summary>
    private void AssertLoading(int request) =>
        Assert.That(NextState(), Is.EqualTo($$"""{"Kind":"Loading","Request":{{request}},"GameVersion":"1.2.3.4"}"""));

    /// <summary>
    /// Takes the state Refused, which has to stand on one line, begin with <paramref name="start"/> and name each of
    /// <paramref name="causes"/> in its error, its last field.
    /// </summary>
    private void AssertRefused(string start, params string[] causes) {
        string state = NextState();
        using var json = JsonDocument.Parse(state);
        string? error = json.RootElement.GetProperty("Error").GetString();
        Assert.That(state, Does.StartWith($"{start}\"Error\":").And.Not.Contain('\n'));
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