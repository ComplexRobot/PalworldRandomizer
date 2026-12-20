using NUnit.Framework;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Wire;

namespace ServicesTests;

/// <summary>
/// Tests of the answers to the queries that a renderer sends about a browser event's default action: each query
/// reaches the shell input once and the decision carries what it returned, and a malformed query reaches nothing.
/// </summary>
public sealed class QueryAnswererTests {
    /// <summary>
    /// The decision to cancel the default action.
    /// </summary>
    private const string _cancel = """{"Kind":"Decision","Version":1,"CancelsDefault":true}""";

    /// <summary>
    /// The decision to keep the default action.
    /// </summary>
    private const string _keep = """{"Kind":"Decision","Version":1,"CancelsDefault":false}""";

    /// <summary>
    /// A key press, the text input after it and a press of a pointer button each reach their member of the shell
    /// input with their values, and the decision carries the member's answer.
    /// </summary>
    [Test]
    public void EachQueryReachesTheShellInputAndTheDecisionCarriesItsAnswer() {
        RecordedInput taking = new(true);
        RecordedInput leaving = new(false);
        string keyPressed = """{"Kind":"KeyPressed","Key":"LetterT","Modifiers":["Control","Shift"]}""";
        Assert.That(QueryAnswerer.Answer(Query(keyPressed), taking), Is.EqualTo(_cancel));
        Assert.That(QueryAnswerer.Answer(Query("""{"Kind":"TextInput"}"""), leaving), Is.EqualTo(_keep));
        Assert.That(QueryAnswerer.Answer(Query("""{"Kind":"PointerButtonPressed","PointerButton":"Back"}"""), taking),
            Is.EqualTo(_cancel));
        Assert.That(taking.Calls, Is.EqualTo((List<string>)["HandleKey LetterT Control, Shift", "HandleButton Back"]));
        Assert.That(leaving.Calls, Is.EqualTo((List<string>)["HandleTextInput"]));
    }

    /// <summary>
    /// A malformed query is rejected before the shell input takes anything.
    /// </summary>
    /// <param name="message">The malformed query message.</param>
    [TestCase("""{"Kind":"Query","Version":1}""")]
    [TestCase("""{"Kind":"Decision","Version":1,"Query":{"Kind":"TextInput"}}""")]
    [TestCase("""{"Kind":"Query","Version":0,"Query":{"Kind":"TextInput"}}""")]
    [TestCase("""{"Kind":"Query","Version":1,"Query":{"Kind":"KeyReleased"}}""")]
    [TestCase("""{"Kind":"Query","Version":1,"Query":{"Kind":"TextInput","Text":"a"}}""")]
    [TestCase("""{"Kind":"Query","Version":1,"Query":{"Kind":"KeyPressed","Key":"F5","Modifiers":[]}}""")]
    [TestCase("""{"Kind":"Query","Version":1,"Query":{"Kind":"KeyPressed","Key":"Tab","Modifiers":"Control"}}""")]
    [TestCase("""{"Kind":"Query","Version":1,"Query":{"Kind":"KeyPressed","Key":"Tab","Modifiers":"""
        + """["Control","Control"]}}""")]
    [TestCase("""{"Kind":"Query","Version":1,"Query":{"Kind":"PointerButtonPressed","PointerButton":3}}""")]
    public void AMalformedQueryReachesNothing(string message) {
        RecordedInput input = new(true);
        Assert.Throws<InvalidDataException>(() => QueryAnswerer.Answer(message, input));
        Assert.That(input.Calls, Is.Empty);
    }

    /// <summary>
    /// The text of a query message around <paramref name="query"/>.
    /// </summary>
    private static string Query(string query) => $$"""{"Kind":"Query","Version":1,"Query":{{query}}}""";

    /// <summary>
    /// A shell input that notes each call and gives the same answer to each.
    /// </summary>
    /// <param name="answer">The answer to each call.</param>
    private sealed class RecordedInput(bool answer) : IShellInput {
        /// <summary>
        /// The calls in their order.
        /// </summary>
        public List<string> Calls { get; } = [];

        /// <inheritdoc/>
        public bool HandleKey(ShellKey key, ShellKeyModifiers modifiers) =>
            Answer($"{nameof(HandleKey)} {key} {modifiers}");

        /// <inheritdoc/>
        public bool HandleTextInput() => Answer(nameof(HandleTextInput));

        /// <inheritdoc/>
        public bool HandleButton(PointerButton button) => Answer($"{nameof(HandleButton)} {button}");

        /// <summary>
        /// Notes <paramref name="call"/> and gives the answer.
        /// </summary>
        private bool Answer(string call) {
            Calls.Add(call);
            return answer;
        }
    }
}