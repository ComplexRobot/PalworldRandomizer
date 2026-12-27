using System.Diagnostics;
using NUnit.Framework;

namespace CSharpTests;

/// <summary>
/// Tests of the requests that the app's process takes and the states that it answers, on a process that each test
/// starts and on the made-up game files.
/// </summary>
public sealed class ProgramRequestsTests {
    /// <summary>The made-up game files.</summary>
    private readonly MadeUpGameFiles _files = new();

    /// <summary>
    /// Deletes the made-up game files.
    /// </summary>
    [OneTimeTearDown]
    public void DeleteFiles() => _files.Dispose();

    /// <summary>
    /// A pair that passes gives each state up to Ready, and its icons lie in the folder Images of the app's data.
    /// </summary>
    [Test]
    public void APairThatPassesIsLoaded() {
        using AppProcess app = new();
        SendPassing(app, 1);
        AssertReady(app, 1);
        string images = Path.Combine(app.DataFolder, "Palworld-Randomizer", "Images");
        string[] icons = Directory.GetFiles(images, "*", SearchOption.AllDirectories);
        Assert.That(icons.Select(icon => Path.GetRelativePath(images, icon)),
            Is.SupersetOf([Path.Combine("InventoryItemIcon", "T_itemicon_Weapon_Bat.png")]));
        Assert.That(icons.Select(Path.GetExtension), Is.All.EqualTo(".png"));
    }

    /// <summary>
    /// A pair that does not pass gives the state of each file, also when a path leads to nothing or to a folder.
    /// </summary>
    [TestCase("archive_updated.pak", MadeUpGameFiles.Mappings,
        """{"Kind":"Refused","Request":1,"Archive":"Passed","Mappings":"OutOfDate","GameVersion":"1.2.4.5","Error":""")]
    [TestCase("missing.pak", MadeUpGameFiles.Mappings,
        """{"Kind":"Refused","Request":1,"Archive":"Unopened","Mappings":"NotTested","GameVersion":null,"Error":""")]
    [TestCase(MadeUpGameFiles.Archive, "",
        """{"Kind":"Refused","Request":1,"Archive":"Passed","Mappings":"Unopened","GameVersion":"1.2.3.4","Error":""")]
    public void APairThatDoesNotPassIsRefused(string archive, string mappings, string state) {
        using AppProcess app = new();
        app.Send(AppProcess.LoadLine(1, _files.PathOf(archive), _files.PathOf(mappings)));
        AssertTesting(app, 1);
        Assert.That(app.ReadLine(), Does.StartWith(state));
    }

    /// <summary>
    /// A loading that cannot save its icons tells so once, on a line that is no state, and goes on.
    /// </summary>
    [Test]
    public void IconsThatAreNotSavedGetOneLine() {
        using AppProcess app = new();
        string images = Path.Combine(app.DataFolder, "Palworld-Randomizer", "Images");
        _ = Directory.CreateDirectory(Path.GetDirectoryName(images)!);
        File.WriteAllText(images, "");
        SendPassing(app, 1);
        AssertTesting(app, 1);
        AssertLoading(app, 1);
        Assert.That(app.ReadLine(), Does.StartWith($"The app could not save the icon {images}"));
        Assert.That(app.ReadLine(), Is.EqualTo("""{"Kind":"Ready","Request":1,"GameVersion":"1.2.3.4"}"""));
    }

    /// <summary>
    /// A loading that fails gives its error.
    /// </summary>
    [Test]
    public void ALoadingThatFailsTellsItsError() {
        using AppProcess app = new();
        app.Send(AppProcess.LoadLine(1, _files.PathOf("archive_without_cages.pak"),
            _files.PathOf(MadeUpGameFiles.Mappings)));
        AssertTesting(app, 1);
        AssertLoading(app, 1);
        Assert.That(app.ReadLine(),
            Does.StartWith("""{"Kind":"LoadingFailed","Request":1,"GameVersion":"1.2.3.4","Error":"""));
    }

    /// <summary>
    /// A second request during the first one ends that, and only its own states follow.
    /// </summary>
    [Test]
    public void ASecondRequestEndsTheFirst() {
        using AppProcess app = new();
        _ = SendHanging(app);
        SendPassing(app, 2);
        AssertReady(app, 2);
    }

    /// <summary>
    /// Stop ends the work on a request, which tells no state after that, and a later request works.
    /// </summary>
    [Test]
    public void StopEndsARequest() {
        using AppProcess app = new();
        string archive = SendHanging(app);
        app.Send(AppProcess.StopLine(1));
        // A pipe that opens for both directions waits for no other program and lets a program that waits for it go on.
        using FileStream pipe = new(archive, FileMode.Open, FileAccess.ReadWrite, FileShare.ReadWrite);
        // A request that still runs refuses the pipe within this time.
        Thread.Sleep(TimeSpan.FromSeconds(1));
        SendPassing(app, 2);
        AssertReady(app, 2);
    }

    /// <summary>
    /// The process ends with its input also while it works on a request.
    /// </summary>
    [Test]
    public void TheProcessEndsWithItsInputDuringARequest() {
        using AppProcess app = new();
        _ = SendHanging(app);
        app.EndInput();
        Assert.That(app.WaitForEnd().ExitCode, Is.Zero);
        Assert.That(app.ReadLine(), Is.Null);
    }

    /// <summary>
    /// The process reads its input also while a request has a state to tell and nobody reads its output, which is full
    /// of lines about a .NET that stays.
    /// </summary>
    [Test]
    public void TheProcessReadsItsInputWhileNobodyReadsItsOutput() {
        const int keptCount = 3_000;
        const int lineCount = 20_000;
        using AppProcess app = new(keptCount);
        // The lines fill the output within this time.
        Thread.Sleep(TimeSpan.FromSeconds(1));
        SendPassing(app, 1);
        app.Send([.. Enumerable.Repeat(AppProcess.StopLine(2), lineCount)]);
    }

    /// <summary>
    /// A line that is no request ends the process with an error that shows the line.
    /// </summary>
    [Test]
    public void ALineThatIsNoRequestEndsTheProcess() {
        using AppProcess app = new();
        app.Send("no request at all");
        (int exitCode, string error) = app.WaitForEnd();
        Assert.That(exitCode, Is.Not.Zero);
        Assert.That(error, Does.Contain("The page sent a line that is no request: no request at all"));
    }

    /// <summary>
    /// The process loads the code that reads the game files with the first request and not before.
    /// </summary>
    [Test]
    public void TheLoaderWaitsForTheFirstRequest() {
        string[] libraries = ["PalworldRandomizer.Core", StartupHook.Library];
        using AppProcess app = new();
        // The process does all that it does without a request within this time.
        Thread.Sleep(TimeSpan.FromSeconds(1));
        Assert.That(libraries.Where(app.HasLoaded), Is.Empty);
        SendPassing(app, 1);
        AssertReady(app, 1);
        Assert.That(libraries.Where(app.HasLoaded), Is.EqualTo(libraries));
    }

    /// <summary>
    /// What a library writes to the console goes to the standard error, so that only states follow the first line.
    /// </summary>
    [Test]
    public void ALibraryWritesNothingBetweenTheStates() {
        using AppProcess app = new(0, new() { ["DOTNET_STARTUP_HOOKS"] = typeof(StartupHook).Assembly.Location });
        SendPassing(app, 1);
        AssertReady(app, 1);
        app.EndInput();
        Assert.That(app.WaitForEnd(), Is.EqualTo((0, $"{StartupHook.Library}\n")));
        Assert.That(app.ReadLine(), Is.Null);
    }

    /// <summary>
    /// The states and the lines about a .NET that stays never mix within a line, although the process writes both at
    /// the same time.
    /// </summary>
    [Test]
    public void StatesAndOtherLinesKeepApart() {
        const int keptCount = 15_000;
        const int requestCount = 50;
        using AppProcess app = new(keptCount);
        app.Send(AppProcess.StopLine(1));
        // The process prepares its answers within this time, while its full output holds the other lines back.
        Thread.Sleep(TimeSpan.FromSeconds(1));
        List<List<string>> rounds =
            [.. Enumerable.Range(1, requestCount).Select(request => OtherLinesDuringRequest(app, request))];
        Assert.That(rounds.Skip(1).Any(lines => lines.Count > 0), "The process did not write both at the same time.");
        List<string> others = [.. rounds.SelectMany(lines => lines)];
        others.AddRange(Enumerable.Repeat(app, keptCount - others.Count).Select(process => process.ReadLine()!));
        Assert.That(others.Distinct().Count(), Is.EqualTo(1));
        Assert.That(others[0], Does.Contain(Path.Combine(app.DataFolder, "mark")));
    }

    /// <summary>
    /// Asks for two files that are missing, reads up to the last state of that request and returns the lines that are
    /// no state.
    /// </summary>
    private static List<string> OtherLinesDuringRequest(AppProcess app, int request) {
        const string unopened = ""","Archive":"Unopened","Mappings":"Unopened","GameVersion":null,"Error":""";
        app.Send(AppProcess.LoadLine(request, "missing", "missing"));
        return [
            .. LinesBefore(app, $$"""{"Kind":"Testing","Request":{{request}}}"""),
            .. LinesBefore(app, $$"""{"Kind":"Refused","Request":{{request}}""" + unopened),
        ];
    }

    /// <summary>
    /// Reads the lines of the process up to the one that starts with <paramref name="state"/> and returns those before
    /// it.
    /// </summary>
    private static List<string> LinesBefore(AppProcess app, string state) {
        List<string> lines = [];

        while (app.ReadLine() is string line && !line.StartsWith(state, StringComparison.Ordinal)) {
            lines.Add(line);
        }

        return lines;
    }

    /// <summary>
    /// Asks for the pair that passes.
    /// </summary>
    private void SendPassing(AppProcess app, int request) => app.Send(AppProcess.LoadLine(request,
        _files.PathOf(MadeUpGameFiles.Archive), _files.PathOf(MadeUpGameFiles.Mappings)));

    /// <summary>
    /// Asks with the number 1 for an archive that does not open, takes the state Testing and returns the path of the
    /// archive. That is a named pipe, whose opening waits for another program, as on a drive that does not answer.
    /// </summary>
    private string SendHanging(AppProcess app) {
        string archive = Path.Combine(app.DataFolder, "hanging.pak");
        using var makePipe = Process.Start("mkfifo", [archive]);
        makePipe.WaitForExit();
        app.Send(AppProcess.LoadLine(1, archive, _files.PathOf(MadeUpGameFiles.Mappings)));
        AssertTesting(app, 1);
        return archive;
    }

    /// <summary>
    /// Reads the states of a request whose pair passes.
    /// </summary>
    private static void AssertReady(AppProcess app, int request) {
        AssertTesting(app, request);
        AssertLoading(app, request);
        Assert.That(app.ReadLine(),
            Is.EqualTo($$"""{"Kind":"Ready","Request":{{request}},"GameVersion":"1.2.3.4"}"""));
    }

    /// <summary>
    /// Reads the state Testing.
    /// </summary>
    private static void AssertTesting(AppProcess app, int request) =>
        Assert.That(app.ReadLine(), Is.EqualTo($$"""{"Kind":"Testing","Request":{{request}}}"""));

    /// <summary>
    /// Reads the state Loading.
    /// </summary>
    private static void AssertLoading(AppProcess app, int request) => Assert.That(app.ReadLine(),
        Is.EqualTo($$"""{"Kind":"Loading","Request":{{request}},"GameVersion":"1.2.3.4"}"""));
}