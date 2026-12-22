using NUnit.Framework;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.Wire;

namespace ServicesTests;

/// <summary>
/// Tests of the reading of the reports that a renderer sends presentation: each report reaches its member once, and a
/// malformed or stale message is rejected before anything reaches a member or the sequence moves.
/// </summary>
[FixtureLifeCycle(LifeCycle.InstancePerTestCase)]
public sealed class ReportReceiverTests {
    /// <summary>
    /// A valid report message with the sequence 1, a click on node 7.
    /// </summary>
    private const string _firstClick = """{"Kind":"Report","Version":1,"Sequence":1"""
        + ""","Report":{"Kind":"Clicked","Node":7}}""";

    /// <summary>
    /// The receiver under test.
    /// </summary>
    private readonly ReportReceiver _receiver = new();

    /// <summary>
    /// The reports that reached presentation.
    /// </summary>
    private readonly RecordedReports _reports = new();

    /// <summary>
    /// A click, a measurement and a press each reach their member once, with the values of the message.
    /// </summary>
    [Test]
    public void EachReportReachesItsMemberWithItsValues() {
        _receiver.Receive(_firstClick, _reports);
        _receiver.Receive(Report(2, """{"Kind":"StripMeasured","Node":3,"Width":600,"Entries":["""
            + """{"Node":4,"Width":100,"Height":36}],"WindowButtonsLeft":0,"WindowButtonsRight":138"""
            + ""","LeadingWidth":40,"TrailingWidth":60}"""), _reports);
        _receiver.Receive(Report(3, """{"Kind":"StripPressed","Node":3,"PointerButton":"Middle","Left":190"""
            + ""","Top":18,"ClickCount":2}"""), _reports);
        Assert.That(_reports.Calls, Is.EqualTo((List<string>)[
            "Clicked 7", "StripMeasured 3 600 [4 100 36] 0 138 40 60", "StripPressed 3 Middle 190 18 2",
        ]));
    }

    /// <summary>
    /// A key press with its modifier keys together, a text input and a press of a pointer button each reach their
    /// member once, with whether the renderer canceled their default action.
    /// </summary>
    [Test]
    public void EachInputReachesItsMemberWithWhetherItsDefaultWasCanceled() {
        _receiver.Receive(Report(1, """{"Kind":"KeyPressed","Key":"LetterT","Modifiers":["Control","Shift"]"""
            + ""","DefaultCanceled":true}"""), _reports);
        _receiver.Receive(Report(2, """{"Kind":"TextInput","DefaultCanceled":false}"""), _reports);
        _receiver.Receive(Report(3, """{"Kind":"PointerButtonPressed","DefaultCanceled":true"""
            + ""","PointerButton":"Back"}"""), _reports);
        Assert.That(_reports.Calls, Is.EqualTo((List<string>)[
            "KeyPressed LetterT Control, Shift True", "TextInput False", "PointerButtonPressed Back True",
        ]));
    }

    /// <summary>
    /// A malformed message is rejected and changes nothing: no member is called, and a valid report with the sequence
    /// 1 is still taken after it.
    /// </summary>
    /// <param name="message">The malformed message.</param>
    [TestCase("{")]
    [TestCase("[]")]
    [TestCase("""{"Kind":"Update","Version":1,"Sequence":1,"Report":{"Kind":"Clicked","Node":7}}""")]
    [TestCase("""{"Kind":"Report","Version":2,"Sequence":1,"Report":{"Kind":"Clicked","Node":7}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Report":{"Kind":"Clicked","Node":7}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":0,"Report":{"Kind":"Clicked","Node":7}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1.5,"Report":{"Kind":"Clicked","Node":7}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"Clicked","Node":7},"Extra":1}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Version":1,"Sequence":1,"Report":{"Kind":"Clicked","Node":7}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"Pressed","Node":7}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"Clicked"}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"Clicked","Node":"7"}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"Clicked","Node":-7}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"Clicked","Node":2147483648}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"Edited","Node":7,"Text":5}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"StripMoved","Node":3,"Left":null"""
        + ""","Top":18,"LeftButtonDown":true}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"StripReleased","Node":3"""
        + ""","PointerButton":"Side","Left":1,"Top":1}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"StripPressed","Node":3"""
        + ""","PointerButton":"Left","Left":1,"Top":1,"ClickCount":0}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"StripMeasured","Node":3,"Width":-1"""
        + ""","Entries":[],"WindowButtonsLeft":0,"WindowButtonsRight":0,"LeadingWidth":0,"TrailingWidth":0}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"KeyReleased"}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"TextInput"}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"TextInput","DefaultCanceled":"true"}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"TextInput","DefaultCanceled":true"""
        + ""","Text":"a"}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"KeyPressed","Key":"F5","Modifiers":[]"""
        + ""","DefaultCanceled":true}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1"""
        + ""","Report":{"Kind":"KeyPressed","Key":"Tab","Modifiers":"Control","DefaultCanceled":true}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1"""
        + ""","Report":{"Kind":"KeyPressed","Key":"Tab","Modifiers":["Control","Control"],"DefaultCanceled":true}}""")]
    [TestCase("""{"Kind":"Report","Version":1,"Sequence":1,"Report":{"Kind":"PointerButtonPressed","PointerButton":3"""
        + ""","DefaultCanceled":true}}""")]
    public void AMalformedMessageIsRejectedAndChangesNothing(string message) {
        Assert.Throws<InvalidDataException>(() => _receiver.Receive(message, _reports));
        Assert.That(_reports.Calls, Is.Empty);
        _receiver.Receive(_firstClick, _reports);
        Assert.That(_reports.Calls, Is.EqualTo((List<string>)["Clicked 7"]));
    }

    /// <summary>
    /// A report whose sequence is not higher than that of the last report taken is stale and rejected, whether it
    /// repeats the last sequence or comes after a later one, and a later report is taken after it.
    /// </summary>
    [Test]
    public void AStaleReportIsRejected() {
        _receiver.Receive(_firstClick, _reports);
        Assert.Throws<InvalidDataException>(() => _receiver.Receive(_firstClick, _reports));
        _receiver.Receive(Report(3, """{"Kind":"Clicked","Node":8}"""), _reports);
        Assert.Throws<InvalidDataException>(() => _receiver.Receive(Report(2, """{"Kind":"Clicked","Node":9}"""),
            _reports));
        _receiver.Receive(Report(4, """{"Kind":"Clicked","Node":10}"""), _reports);
        Assert.That(_reports.Calls, Is.EqualTo((List<string>)["Clicked 7", "Clicked 8", "Clicked 10"]));
    }

    /// <summary>
    /// The text of a report message with <paramref name="sequence"/> around <paramref name="report"/>.
    /// </summary>
    private static string Report(int sequence, string report) =>
        $$"""{"Kind":"Report","Version":1,"Sequence":{{sequence}},"Report":{{report}}}""";

    /// <summary>
    /// Reports that note each call as its member's name and its values.
    /// </summary>
    private sealed class RecordedReports : IRendererReports {
        /// <summary>
        /// The calls in their order.
        /// </summary>
        public List<string> Calls { get; } = [];

        /// <inheritdoc/>
        public void Clicked(int node) => Calls.Add($"{nameof(Clicked)} {node}");

        /// <inheritdoc/>
        public void ContextRequested(int node) => Calls.Add($"{nameof(ContextRequested)} {node}");

        /// <inheritdoc/>
        public void Edited(int node, string text) => Calls.Add($"{nameof(Edited)} {node} {text}");

        /// <inheritdoc/>
        public void PopUpClosed(int node) => Calls.Add($"{nameof(PopUpClosed)} {node}");

        /// <inheritdoc/>
        public void StripMeasured(int node, MeasuredStrip measurement) => Calls.Add($"{nameof(StripMeasured)} {node} "
            + $"{measurement.Width} [{string.Join(", ", measurement.Entries.Select(Describe))}] "
            + $"{measurement.WindowButtonsLeft} {measurement.WindowButtonsRight} {measurement.LeadingWidth} "
            + $"{measurement.TrailingWidth}");

        /// <inheritdoc/>
        public void StripPressed(int node, PointerButton button, StripPoint point, int clickCount) =>
            Calls.Add($"{nameof(StripPressed)} {node} {button} {point.Left} {point.Top} {clickCount}");

        /// <inheritdoc/>
        public void StripMoved(int node, StripPoint point, bool leftButtonDown) =>
            Calls.Add($"{nameof(StripMoved)} {node} {point.Left} {point.Top} {leftButtonDown}");

        /// <inheritdoc/>
        public void StripReleased(int node, PointerButton button, StripPoint point) =>
            Calls.Add($"{nameof(StripReleased)} {node} {button} {point.Left} {point.Top}");

        /// <inheritdoc/>
        public void StripCaptureLost(int node) => Calls.Add($"{nameof(StripCaptureLost)} {node}");

        /// <inheritdoc/>
        public void KeyPressed(ShellKey key, ShellKeyModifiers modifiers, bool defaultCanceled) =>
            Calls.Add($"{nameof(KeyPressed)} {key} {modifiers} {defaultCanceled}");

        /// <inheritdoc/>
        public void TextInput(bool defaultCanceled) => Calls.Add($"{nameof(TextInput)} {defaultCanceled}");

        /// <inheritdoc/>
        public void PointerButtonPressed(PointerButton button, bool defaultCanceled) =>
            Calls.Add($"{nameof(PointerButtonPressed)} {button} {defaultCanceled}");

        /// <summary>
        /// The node and the size of <paramref name="entry"/>.
        /// </summary>
        private static string Describe(MeasuredEntry entry) => $"{entry.Node} {entry.Width} {entry.Height}";
    }
}