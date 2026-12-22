using System.Collections.Concurrent;
using System.Text.Json;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Startup;
using PalworldRandomizer.Presentation.Storage;
using PalworldRandomizer.Presentation.Wire;

namespace ServicesTests;

/// <summary>
/// Tests of the link of the started app to a renderer: the window goes out as one update at the end of a turn of the
/// app's thread, each report reaches its element at the end of the turn in which it came, a tab strip sends its places
/// once it was measured, and the errors of reports and of the renderer reach the error log.
/// </summary>
[FixtureLifeCycle(LifeCycle.InstancePerTestCase)]
public sealed class RendererLinkTests {
    /// <summary>
    /// The width of the measured strip.
    /// </summary>
    private const double _stripWidth = 1000;

    /// <summary>
    /// The measured width of the leading node and of the trailing node of the strip.
    /// </summary>
    private const double _endWidth = 60;

    /// <summary>
    /// The measured width of each entry.
    /// </summary>
    private const double _entryWidth = 120;

    /// <summary>
    /// The measured height of each entry.
    /// </summary>
    private const double _entryHeight = 36;

    /// <summary>
    /// The thread of the app, whose posted work runs only when a test runs it.
    /// </summary>
    private readonly QueuedContext _context = new();

    /// <summary>
    /// The updates that the link handed the renderer, in their order.
    /// </summary>
    private readonly List<string> _updates = [];

    /// <summary>
    /// The entries of the error log, in their order.
    /// </summary>
    private readonly List<string> _loggedErrors = [];

    /// <summary>
    /// The synchronization context of the test's thread before the test.
    /// </summary>
    private readonly SynchronizationContext? _earlierContext = SynchronizationContext.Current;

    /// <summary>
    /// The link under test, made on the thread of the app with the started app.
    /// </summary>
    private readonly RendererLink _link;

    /// <summary>
    /// Makes the thread of the test the thread of the app, starts the app and links it to the recorded updates.
    /// </summary>
    public RendererLinkTests() {
        SynchronizationContext.SetSynchronizationContext(_context);
        StartedApp started = new AppStart().Start(new EmptySettingsStorage(), new RecordedErrorLog(_loggedErrors));
        _link = new(started, _updates.Add);
    }

    /// <summary>
    /// Gives the test's thread back its synchronization context.
    /// </summary>
    [TearDown]
    public void GiveBackTheContext() => SynchronizationContext.SetSynchronizationContext(_earlierContext);

    /// <summary>
    /// Drawing the window hands the renderer nothing until the turn ends, and then one update that makes the window
    /// and the tab strip.
    /// </summary>
    [Test]
    public void TheWindowGoesOutAsOneUpdateAtTheEndOfTheTurn() {
        _link.Draw();
        Assert.That(_updates, Is.Empty);
        _context.RunAll();
        Assert.That(_updates, Has.Count.EqualTo(1));
        Assert.That(Operations(_updates[0]).Select(Kind), Does.Contain("MakeWindow").And.Contain("MakeStrip"));
    }

    /// <summary>
    /// A click on the language button reaches it at the end of the turn, and the next update opens its list.
    /// </summary>
    [Test]
    public void AClickOnTheLanguageButtonOpensItsList() {
        List<JsonElement> drawn = DrawnOperations();
        JsonElement popUp = drawn.Single(operation => Kind(operation) == "MakePopUp"
            && drawn.Any(rows => Kind(rows) == "SetRows" && Node(rows) == Number(operation, "List")
                && rows.GetProperty("Rows").GetArrayLength() > 0));
        _link.Receive(Report(1, $$"""{"Kind":"Clicked","Node":{{Number(popUp, "Button")}}}"""));
        Assert.That(_updates, Has.Count.EqualTo(1));
        _context.RunAll();
        Assert.That(Operations(_updates[^1]).Any(operation => Kind(operation) == "SetOpen"
            && Node(operation) == Node(popUp) && operation.GetProperty("Open").GetBoolean()), Is.True);
    }

    /// <summary>
    /// A measurement of the entries that the strip shows sends a place for each of them with the next update, and a
    /// measurement of other entries sends none and logs no error.
    /// </summary>
    [Test]
    public void AMeasuredStripSendsThePlacesOfItsEntries() {
        List<JsonElement> drawn = DrawnOperations();
        int strip = Node(drawn.Single(operation => Kind(operation) == "MakeStrip"));
        List<int> entries = [.. drawn.Last(operation => Kind(operation) == "SetEntries" && Node(operation) == strip)
            .GetProperty("Entries").EnumerateArray().Select(static entry => entry.GetInt32())];
        _link.Receive(Report(1, Measurement(strip, [.. entries.Skip(1)])));
        _context.RunAll();
        Assert.That(PlacesOf(strip), Is.Empty);
        _link.Receive(Report(2, Measurement(strip, entries)));
        _context.RunAll();
        Assert.That(PlacesOf(strip), Is.EquivalentTo(entries));
        Assert.That(_loggedErrors, Is.Empty);
    }

    /// <summary>
    /// The text of an edit does not go back to the box, where it would overwrite what the user typed since.
    /// </summary>
    [Test]
    public void AnEditDoesNotGoBackToItsBox() {
        int box = Node(DrawnOperations().Single(operation => Kind(operation) == "MakeTextBox"));
        _link.Receive(Report(1, $$"""{"Kind":"Edited","Node":{{box}},"Text":"p"}"""));
        _context.RunAll();
        Assert.That(_updates.Skip(1).SelectMany(Operations).Where(operation => Kind(operation) == "SetBoxText"),
            Is.Empty);
        Assert.That(_loggedErrors, Is.Empty);
    }

    /// <summary>
    /// A report of a node that takes no such report reaches no element, and its error reaches the error log.
    /// </summary>
    [Test]
    public void AReportOfANodeThatTakesNoSuchReportIsLogged() {
        _ = DrawnOperations();
        _link.Receive(Report(1, """{"Kind":"Clicked","Node":999999}"""));
        _context.RunAll();
        Assert.That(_loggedErrors, Has.Some.Contains("Clicked of node 999999"));
    }

    /// <summary>
    /// An error that the renderer reports reaches the error log with its text at the end of the turn.
    /// </summary>
    [Test]
    public void AnErrorOfTheRendererIsLogged() {
        _link.ReportError("InvalidMessageError: Update 2 is not the next update");
        Assert.That(_loggedErrors, Is.Empty);
        _context.RunAll();
        Assert.That(_loggedErrors, Has.Some.Contains("Update 2 is not the next update"));
    }

    /// <summary>
    /// The operations of the update that drawing the window sends.
    /// </summary>
    private List<JsonElement> DrawnOperations() {
        _link.Draw();
        _context.RunAll();
        return Operations(_updates.Single());
    }

    /// <summary>
    /// The nodes that the places of the strip in the last update move, or none when it sets no places of the strip.
    /// </summary>
    private List<int> PlacesOf(int strip) => [.. Operations(_updates[^1])
        .Where(operation => Kind(operation) == "SetPlaces" && Node(operation) == strip)
        .SelectMany(static operation => operation.GetProperty("Places").EnumerateArray())
        .Select(static place => Node(place))];

    /// <summary>
    /// The operations of the update message, each cloned out of the parsed message.
    /// </summary>
    private static List<JsonElement> Operations(string update) {
        using var message = JsonDocument.Parse(update);
        return [.. message.RootElement.GetProperty("Operations").EnumerateArray().Select(static item => item.Clone())];
    }

    /// <summary>
    /// The kind of the operation.
    /// </summary>
    private static string Kind(JsonElement operation) => operation.GetProperty("Kind").GetString() ?? "";

    /// <summary>
    /// The node of the operation or the place.
    /// </summary>
    private static int Node(JsonElement item) => Number(item, "Node");

    /// <summary>
    /// The number in the field of the operation.
    /// </summary>
    private static int Number(JsonElement operation, string field) => operation.GetProperty(field).GetInt32();

    /// <summary>
    /// The report message with the sequence and the report.
    /// </summary>
    private static string Report(int sequence, string report) =>
        $$"""{"Kind":"Report","Version":1,"Sequence":{{sequence}},"Report":{{report}}}""";

    /// <summary>
    /// The report of a measurement of the strip that shows the entries, each of the same size, without room for window
    /// buttons.
    /// </summary>
    private static string Measurement(int strip, List<int> entries) => JsonSerializer.Serialize(new {
        Kind = "StripMeasured",
        Node = strip,
        Width = _stripWidth,
        Entries = entries.Select(static entry => new { Node = entry, Width = _entryWidth, Height = _entryHeight }),
        WindowButtonsLeft = 0,
        WindowButtonsRight = 0,
        LeadingWidth = _endWidth,
        TrailingWidth = _endWidth,
    });

    /// <summary>
    /// A synchronization context that keeps the work posted to it, from any thread, until the test runs it.
    /// </summary>
    private sealed class QueuedContext : SynchronizationContext {
        /// <summary>
        /// The posted work, in its order.
        /// </summary>
        private readonly ConcurrentQueue<(SendOrPostCallback Callback, object? State)> _work = new();

        /// <inheritdoc/>
        public override void Post(SendOrPostCallback callback, object? state) => _work.Enqueue((callback, state));

        /// <summary>
        /// Runs the posted work, and the work that it posts, until none is left.
        /// </summary>
        public void RunAll() {
            while (_work.TryDequeue(out (SendOrPostCallback Callback, object? State) item)) {
                item.Callback(item.State);
            }
        }
    }

    /// <summary>
    /// A settings storage in which no settings file was ever written.
    /// </summary>
    private sealed class EmptySettingsStorage : ISettingsStorage {
        /// <inheritdoc/>
        public string? Read(string name) => null;

        /// <inheritdoc/>
        public void Write(string name, string text) { }
    }

    /// <summary>
    /// An error log that keeps each entry in <paramref name="entries"/>.
    /// </summary>
    /// <param name="entries">The list that takes each entry.</param>
    private sealed class RecordedErrorLog(List<string> entries) : IErrorLog {
        /// <inheritdoc/>
        public void Append(string entry) => entries.Add(entry);
    }
}