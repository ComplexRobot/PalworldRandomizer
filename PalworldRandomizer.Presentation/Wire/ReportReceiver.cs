using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// Takes the reports that a renderer sends of the user's acts and input. It reads each message whole, with a
/// check of every value, and rejects a message that fails a check, or whose sequence is not higher than that of the
/// last report it took, with an <see cref="InvalidDataException"/>, before any report reaches
/// <see cref="IRendererReports"/>. A renderer numbers its reports from 1 up, in the order in which it sends them, so
/// a repeated or late report is stale.
/// </summary>
public sealed class ReportReceiver {
    /// <summary>
    /// The reader of each kind of report by its tag, which checks the report's values and returns the call that hands
    /// them on.
    /// </summary>
    private static readonly IReadOnlyDictionary<string, Func<WireObject, Action<IRendererReports>>> _readers =
        new Dictionary<string, Func<WireObject, Action<IRendererReports>>> {
            [nameof(IRendererReports.Clicked)] = ReadClicked,
            [nameof(IRendererReports.ContextRequested)] = ReadContextRequested,
            [nameof(IRendererReports.Edited)] = ReadEdited,
            [nameof(IRendererReports.PopUpClosed)] = ReadPopUpClosed,
            [nameof(IRendererReports.StripMeasured)] = ReadStripMeasured,
            [nameof(IRendererReports.StripPressed)] = ReadStripPressed,
            [nameof(IRendererReports.StripMoved)] = ReadStripMoved,
            [nameof(IRendererReports.StripReleased)] = ReadStripReleased,
            [nameof(IRendererReports.StripCaptureLost)] = ReadStripCaptureLost,
            [nameof(IRendererReports.KeyPressed)] = ReadKeyPressed,
            [nameof(IRendererReports.TextInput)] = ReadTextInput,
            [nameof(IRendererReports.PointerButtonPressed)] = ReadPointerButtonPressed,
        };

    /// <summary>
    /// The sequence of the last report taken, 0 before the first.
    /// </summary>
    private int _lastSequence;

    /// <summary>
    /// Hands the report in <paramref name="message"/>, the text of a report message, to <paramref name="reports"/>,
    /// once the whole message passed every check and its sequence is higher than that of the last report taken.
    /// </summary>
    /// <exception cref="InvalidDataException">
    /// The message failed a check or is stale. Nothing reached <paramref name="reports"/>.
    /// </exception>
    public void Receive(string message, IRendererReports reports) {
        (int sequence, Action<IRendererReports> deliver) = WireObject.Parse(message, ReadMessage);

        if (sequence <= _lastSequence) {
            throw new InvalidDataException(
                $"Report {sequence} is stale, because report {_lastSequence} came before it");
        }

        _lastSequence = sequence;
        deliver(reports);
    }

    /// <summary>
    /// The sequence of the report message <paramref name="message"/> and the call that hands its report on.
    /// </summary>
    private static (int Sequence, Action<IRendererReports> Deliver) ReadMessage(WireObject message) {
        message.Expect(WireField.Kind, WireTag.Report);
        message.ExpectVersion();
        return (message.PositiveInteger(WireField.Sequence), message.Tagged(WireField.Report, _readers));
    }

    /// <summary>
    /// The call that hands on the click of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadClicked(WireObject report) {
        int node = report.PositiveInteger(WireField.Node);
        return reports => reports.Clicked(node);
    }

    /// <summary>
    /// The call that hands on the context request of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadContextRequested(WireObject report) {
        int node = report.PositiveInteger(WireField.Node);
        return reports => reports.ContextRequested(node);
    }

    /// <summary>
    /// The call that hands on the edit of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadEdited(WireObject report) {
        int node = report.PositiveInteger(WireField.Node);
        string text = report.Text(WireField.Text);
        return reports => reports.Edited(node, text);
    }

    /// <summary>
    /// The call that hands on the closing of a pop-up of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadPopUpClosed(WireObject report) {
        int node = report.PositiveInteger(WireField.Node);
        return reports => reports.PopUpClosed(node);
    }

    /// <summary>
    /// The call that hands on the measurement of a tab strip of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadStripMeasured(WireObject report) {
        int node = report.PositiveInteger(WireField.Node);
        MeasuredStrip measurement = new(report.Size(WireField.Width),
            report.Objects(WireField.Entries, ReadMeasuredEntry), report.Size(WireField.WindowButtonsLeft),
            report.Size(WireField.WindowButtonsRight), report.Size(WireField.LeadingWidth),
            report.Size(WireField.TrailingWidth));
        return reports => reports.StripMeasured(node, measurement);
    }

    /// <summary>
    /// The call that hands on the press in a tab strip of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadStripPressed(WireObject report) {
        int node = report.PositiveInteger(WireField.Node);
        PointerButton button = report.Choice(WireField.PointerButton, WireNames.PointerButtons);
        StripPoint point = ReadPoint(report);
        int clickCount = report.PositiveInteger(WireField.ClickCount);
        return reports => reports.StripPressed(node, button, point, clickCount);
    }

    /// <summary>
    /// The call that hands on the move in a tab strip of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadStripMoved(WireObject report) {
        int node = report.PositiveInteger(WireField.Node);
        StripPoint point = ReadPoint(report);
        bool leftButtonDown = report.Flag(WireField.LeftButtonDown);
        return reports => reports.StripMoved(node, point, leftButtonDown);
    }

    /// <summary>
    /// The call that hands on the release in a tab strip of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadStripReleased(WireObject report) {
        int node = report.PositiveInteger(WireField.Node);
        PointerButton button = report.Choice(WireField.PointerButton, WireNames.PointerButtons);
        StripPoint point = ReadPoint(report);
        return reports => reports.StripReleased(node, button, point);
    }

    /// <summary>
    /// The call that hands on the loss of the pointer capture of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadStripCaptureLost(WireObject report) {
        int node = report.PositiveInteger(WireField.Node);
        return reports => reports.StripCaptureLost(node);
    }

    /// <summary>
    /// The call that hands on the key press of <paramref name="report"/>, with its modifier keys together.
    /// </summary>
    private static Action<IRendererReports> ReadKeyPressed(WireObject report) {
        ShellKey key = report.Choice(WireField.Key, WireNames.Keys);
        ShellKeyModifiers modifiers = report.Choices(WireField.Modifiers, WireNames.Modifiers)
            .Aggregate(ShellKeyModifiers.None, static (held, modifier) => held | modifier);
        bool defaultCanceled = report.Flag(WireField.DefaultCanceled);
        return reports => reports.KeyPressed(key, modifiers, defaultCanceled);
    }

    /// <summary>
    /// The call that hands on the text input of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadTextInput(WireObject report) {
        bool defaultCanceled = report.Flag(WireField.DefaultCanceled);
        return reports => reports.TextInput(defaultCanceled);
    }

    /// <summary>
    /// The call that hands on the press of a pointer button of <paramref name="report"/>.
    /// </summary>
    private static Action<IRendererReports> ReadPointerButtonPressed(WireObject report) {
        PointerButton button = report.Choice(WireField.PointerButton, WireNames.PointerButtons);
        bool defaultCanceled = report.Flag(WireField.DefaultCanceled);
        return reports => reports.PointerButtonPressed(button, defaultCanceled);
    }

    /// <summary>
    /// The point in a tab strip in the fields <see cref="WireField.Left"/> and <see cref="WireField.Top"/> of
    /// <paramref name="report"/>.
    /// </summary>
    private static StripPoint ReadPoint(WireObject report) =>
        new(report.Finite(WireField.Left), report.Finite(WireField.Top));

    /// <summary>
    /// The measured entry of a tab strip that <paramref name="entry"/> holds.
    /// </summary>
    private static MeasuredEntry ReadMeasuredEntry(WireObject entry) =>
        new(entry.PositiveInteger(WireField.Node), entry.Size(WireField.Width), entry.Size(WireField.Height));
}