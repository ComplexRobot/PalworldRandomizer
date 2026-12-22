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
/// once it was measured, the input policy goes out at the start and when it changes, an input acts only when the
/// renderer canceled its default action, and the errors of reports and of the renderer reach the error log.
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
    /// The key of new tab.
    /// </summary>
    private const string _newTabKey = "LetterT";

    /// <summary>
    /// The key that closes an open pop-up list.
    /// </summary>
    private const string _escapeKey = "Escape";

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
        JsonElement popUp = LanguagePopUp(drawn);
        _link.Receive(Report(1, $$"""{"Kind":"Clicked","Node":{{LanguageButton(drawn)}}}"""));
        Assert.That(_updates, Has.Count.EqualTo(1));
        _context.RunAll();
        Assert.That(Operations(_updates[^1]).Any(operation => Kind(operation) == "SetOpen"
            && Node(operation) == Node(popUp) && operation.GetProperty("Open").GetBoolean()), Is.True);
    }

    /// <summary>
    /// A click on the entry of the plus, which a renderer reports when no pointer pressed it, opens one tab, and a
    /// click on the entry of the first tab then selects that tab again. The strip was never measured, so no point is
    /// needed.
    /// </summary>
    [Test]
    public void AClickOnAStripEntryChoosesTheEntry() {
        List<JsonElement> drawn = DrawnOperations();
        int strip = Node(drawn.Single(operation => Kind(operation) == "MakeStrip"));
        List<int> entries = EntriesOf(drawn, strip);
        _link.Receive(Report(1, $$"""{"Kind":"Clicked","Node":{{entries[^1]}}}"""));
        _context.RunAll();
        List<JsonElement> added = Operations(_updates[^1]);
        Assert.That(EntriesOf(added, strip), Has.Count.EqualTo(entries.Count + 1));
        Assert.That(SelectedEntries(added), Is.EqualTo((List<int>)[EntriesOf(added, strip)[^2]]));
        _link.Receive(Report(2, $$"""{"Kind":"Clicked","Node":{{entries[0]}}}"""));
        _context.RunAll();
        Assert.That(SelectedEntries(Operations(_updates[^1])), Is.EqualTo((List<int>)[entries[0]]));
        Assert.That(_loggedErrors, Is.Empty);
    }

    /// <summary>
    /// A measurement of the entries that the strip shows sends a place for each of them with the next update, and a
    /// measurement of other entries sends none and logs no error.
    /// </summary>
    [Test]
    public void AMeasuredStripSendsThePlacesOfItsEntries() {
        List<JsonElement> drawn = DrawnOperations();
        int strip = Node(drawn.Single(operation => Kind(operation) == "MakeStrip"));
        List<int> entries = EntriesOf(drawn, strip);
        _link.Receive(Report(1, Measurement(strip, [.. entries.Skip(1)])));
        _context.RunAll();
        Assert.That(PlacesOf(strip), Is.Empty);
        _link.Receive(Report(2, Measurement(strip, entries)));
        _context.RunAll();
        Assert.That(PlacesOf(strip), Is.EquivalentTo(entries));
        Assert.That(_loggedErrors, Is.Empty);
    }

    /// <summary>
    /// The first update carries one input policy, which names new tab. The update that opens the language list carries
    /// a policy that names Escape too, and an update that changes nothing of the policy carries none.
    /// </summary>
    [Test]
    public void TheInputPolicyGoesOutAtTheStartAndWhenItChanges() {
        List<JsonElement> drawn = DrawnOperations();
        List<string> first = KeysOf(drawn.Single(IsPolicy));
        Assert.That(first, Does.Contain(_newTabKey).And.Not.Contain(_escapeKey));
        _link.Receive(NewTabPress(1, drawn, true));
        _context.RunAll();
        Assert.That(_updates, Has.Count.EqualTo(2));
        Assert.That(Operations(_updates[^1]).Any(IsPolicy), Is.False);
        _link.Receive(Report(2, $$"""{"Kind":"Clicked","Node":{{LanguageButton(drawn)}}}"""));
        _context.RunAll();
        List<string> withOpenList = KeysOf(Operations(_updates[^1]).Single(IsPolicy));
        Assert.That(withOpenList, Does.Contain(_newTabKey).And.Contain(_escapeKey));
    }

    /// <summary>
    /// The key press of new tab opens a tab when the renderer canceled its default action, and does nothing when the
    /// default action ran.
    /// </summary>
    [Test]
    public void AKeyActsOnlyWhenTheRendererCanceledItsDefault() {
        List<JsonElement> drawn = DrawnOperations();
        _link.Receive(NewTabPress(1, drawn, false));
        _context.RunAll();
        Assert.That(_updates, Has.Count.EqualTo(1));
        _link.Receive(NewTabPress(2, drawn, true));
        _context.RunAll();
        Assert.That(_updates, Has.Count.EqualTo(2));
        Assert.That(Operations(_updates[^1]).Count(static operation => Kind(operation) == "MakeStripEntry"),
            Is.EqualTo(1));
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
    /// The entries that the last of the operations that sets the entries of the strip gives it.
    /// </summary>
    private static List<int> EntriesOf(List<JsonElement> operations, int strip) =>
        [.. operations.Last(operation => Kind(operation) == "SetEntries" && Node(operation) == strip)
            .GetProperty("Entries").EnumerateArray().Select(static entry => entry.GetInt32())];

    /// <summary>
    /// The entries whose last mark among the operations is that of the selected tab, in the order of the marks.
    /// </summary>
    private static List<int> SelectedEntries(List<JsonElement> operations) =>
        [.. operations.Where(static operation => Kind(operation) == "SetSelected").GroupBy(Node)
            .Where(static marks => marks.Last().GetProperty("Selected").GetBoolean())
            .Select(static marks => marks.Key)];

    /// <summary>
    /// The operation of the first draw that makes the pop-up of the language list, the only list with rows then.
    /// </summary>
    private static JsonElement LanguagePopUp(List<JsonElement> drawn) => drawn.Single(operation =>
        Kind(operation) == "MakePopUp" && drawn.Any(rows => Kind(rows) == "SetRows"
            && Node(rows) == Number(operation, "List") && rows.GetProperty("Rows").GetArrayLength() > 0));

    /// <summary>
    /// The node of the language button.
    /// </summary>
    private static int LanguageButton(List<JsonElement> drawn) => Number(LanguagePopUp(drawn), "Button");

    /// <summary>
    /// Whether the operation sets the input policy.
    /// </summary>
    private static bool IsPolicy(JsonElement operation) => Kind(operation) == "SetInputPolicy";

    /// <summary>
    /// The key of each key press that the input policy names, in its order.
    /// </summary>
    private static List<string> KeysOf(JsonElement policy) =>
        [.. policy.GetProperty("KeyPresses").EnumerateArray().Select(KeyOf)];

    /// <summary>
    /// The key of the key press.
    /// </summary>
    private static string KeyOf(JsonElement keyPress) => keyPress.GetProperty("Key").GetString() ?? "";

    /// <summary>
    /// The report message of the first key press with T that the policy of the first draw names, which is new tab with
    /// the modifier key of the system that the test runs on.
    /// </summary>
    private static string NewTabPress(int sequence, List<JsonElement> drawn, bool defaultCanceled) {
        JsonElement keyPress = drawn.Single(IsPolicy).GetProperty("KeyPresses").EnumerateArray()
            .First(static candidate => KeyOf(candidate) == _newTabKey);
        return Report(sequence, JsonSerializer.Serialize(new {
            Kind = "KeyPressed",
            Key = _newTabKey,
            Modifiers = keyPress.GetProperty("Modifiers"),
            DefaultCanceled = defaultCanceled,
        }));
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