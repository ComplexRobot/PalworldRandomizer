using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// Draws elements as nodes of a renderer that runs elsewhere, by writing each change as an operation of an update, and
/// hands each report of the renderer to the element that it is of. Writes and reports run on <paramref name="thread"/>,
/// and the operations that one turn of that thread writes go out as one update at its end.
/// </summary>
/// <param name="apply">Hands the renderer the text of an update message, without waiting for it to apply it.</param>
/// <param name="thread">The thread that the app runs on.</param>
internal sealed class WireDrawing(Action<string> apply, AppThread thread)
    : IFrameworkDrawing<WireNode>, IRendererReports {
    /// <summary>
    /// The writer of the operations that go out with the next update.
    /// </summary>
    private readonly UpdateWriter _writer = new();

    /// <summary>
    /// The click of each button and list row, by the number of its node.
    /// </summary>
    private readonly Dictionary<int, Action> _clicks = [];

    /// <summary>
    /// The request for the context menu of each button, by the number of its node.
    /// </summary>
    private readonly Dictionary<int, Action> _contextRequests = [];

    /// <summary>
    /// The edit of each text box, by the number of its node.
    /// </summary>
    private readonly Dictionary<int, Action<string>> _edits = [];

    /// <summary>
    /// The text that each text box holds as far as this drawing knows, from the last operation that set it or the last
    /// report of an edit, by the number of its node.
    /// </summary>
    private readonly Dictionary<int, string> _boxTexts = [];

    /// <summary>
    /// What follows the closing of each pop-up, by the number of its node.
    /// </summary>
    private readonly Dictionary<int, Action> _closings = [];

    /// <summary>
    /// Each tab strip, by the number of its node.
    /// </summary>
    private readonly Dictionary<int, WireStrip> _strips = [];

    /// <summary>
    /// The tab strips whose places go out with the next update.
    /// </summary>
    private readonly HashSet<WireStrip> _stripsToPlace = [];

    /// <summary>
    /// The number of the node made last, or zero before the first.
    /// </summary>
    private int _lastNode;

    /// <summary>
    /// Whether the next update waits for the end of the turn of the thread of the app.
    /// </summary>
    private bool _updatePending;

    /// <inheritdoc/>
    public WireNode MakeWindow(WireNode content) => Make(node => _writer.MakeWindow(node, content.Number));

    /// <inheritdoc/>
    public WireNode MakeContainer(ElementRole role, ContainerDirection direction, bool scrolls) =>
        Make(node => _writer.MakeContainer(node, role, direction, scrolls));

    /// <inheritdoc/>
    public WireNode MakeText(ElementRole role) => Make(node => _writer.MakeText(node, role));

    /// <inheritdoc/>
    public WireNode MakeSymbol(ElementRole role) => Make(node => _writer.MakeSymbol(node, role));

    /// <inheritdoc/>
    public WireNode MakePicture(ElementRole role) => Make(node => _writer.MakePicture(node, role));

    /// <inheritdoc/>
    public WireNode MakeButton(ElementRole role, WireNode content, bool activatesOnPress) =>
        Make(node => _writer.MakeButton(node, role, content.Number, activatesOnPress));

    /// <inheritdoc/>
    public WireNode MakePopUpList(ElementRole role) => Make(node => _writer.MakePopUpList(node, role));

    /// <inheritdoc/>
    public WireNode MakeListRow(WireNode content) => Make(node => _writer.MakeListRow(node, content.Number));

    /// <inheritdoc/>
    public WireNode MakePopUp(WireNode button, WireNode list, PopUpAlignment alignment, Action closed) {
        WireNode popUp = Make(node => _writer.MakePopUp(node, button.Number, list.Number, alignment));
        _closings[popUp.Number] = closed;
        return popUp;
    }

    /// <inheritdoc/>
    public WireNode MakeTextBox(ElementRole role) => Make(node => _writer.MakeTextBox(node, role));

    /// <summary>
    /// Makes the node of a tab strip with its leading and trailing node. Each change of <paramref name="strip"/> sends
    /// its places with the next update, and the start of a drag captures the pointer.
    /// </summary>
    public WireNode MakeStrip(ITabStrip strip, WireNode leading, WireNode trailing) {
        WireNode node = Make(number => _writer.MakeStrip(number, leading.Number, trailing.Number));
        WireStrip drawn = new(node, strip);
        _strips[node.Number] = drawn;
        strip.Changed += (_, _) => RunOnUIThread(node, () => Write(() => _ = _stripsToPlace.Add(drawn)));
        strip.DragStarted += (_, _) => RunOnUIThread(node, () => Write(() => _writer.CapturePointer(node.Number)));
        return node;
    }

    /// <inheritdoc/>
    public WireNode MakeStripEntry(WireNode content) => Make(node => _writer.MakeStripEntry(node, content.Number));

    /// <inheritdoc/>
    public void SetTitle(WireNode window, string title) => Write(() => _writer.SetTitle(window.Number, title));

    /// <inheritdoc/>
    public void SetChildren(WireNode container, ContainerDirection direction,
        IReadOnlyList<(WireNode Drawn, bool Fills)> children) =>
        Write(() => _writer.SetChildren(container.Number,
            [.. children.Select(static child => (Node: child.Drawn.Number, child.Fills))]));

    /// <inheritdoc/>
    public void SetRows(WireNode list, IReadOnlyList<WireNode> rows) =>
        Write(() => _writer.SetRows(list.Number, Numbers(rows)));

    /// <inheritdoc/>
    public void SetEntries(WireNode strip, IReadOnlyList<WireNode> entries) => Write(() => {
        _writer.SetEntries(strip.Number, Numbers(entries));
        _strips[strip.Number].ShowEntries(entries);
    });

    /// <inheritdoc/>
    public void SetSelected(WireNode entry, bool selected) =>
        Write(() => _writer.SetSelected(entry.Number, selected));

    /// <inheritdoc/>
    public void SetText(WireNode drawn, string text) => Write(() => _writer.SetText(drawn.Number, text));

    /// <inheritdoc/>
    public void SetCharacter(WireNode drawn, string character) =>
        Write(() => _writer.SetCharacter(drawn.Number, character));

    /// <inheritdoc/>
    public void SetPicture(WireNode drawn, string name) => Write(() => _writer.SetPicture(drawn.Number, name));

    /// <summary>
    /// Sets the text of the text box unless the box already holds it. An edit that the renderer reported does not go
    /// back to it, because the user may have typed more since, which it would overwrite.
    /// </summary>
    public void SetBoxText(WireNode drawn, string text) {
        if (_boxTexts.GetValueOrDefault(drawn.Number) == text) {
            return;
        }

        _boxTexts[drawn.Number] = text;
        Write(() => _writer.SetBoxText(drawn.Number, text));
    }

    /// <inheritdoc/>
    public void SetPlaceholder(WireNode drawn, string placeholder) =>
        Write(() => _writer.SetPlaceholder(drawn.Number, placeholder));

    /// <inheritdoc/>
    public void SetOpen(WireNode popUp, bool open) => Write(() => _writer.SetOpen(popUp.Number, open));

    /// <summary>
    /// Shows or hides the node. The renderer knows the role of each node from its making, so the operation leaves out
    /// <paramref name="role"/>.
    /// </summary>
    public void SetShown(WireNode drawn, ElementRole role, bool shown) =>
        Write(() => _writer.SetShown(drawn.Number, shown));

    /// <inheritdoc/>
    public void SetEnabled(WireNode drawn, bool enabled) => Write(() => _writer.SetEnabled(drawn.Number, enabled));

    /// <inheritdoc/>
    public void OnClick(WireNode button, Action click) => _clicks[button.Number] = click;

    /// <inheritdoc/>
    public void OnContextRequest(WireNode button, Action request) => _contextRequests[button.Number] = request;

    /// <inheritdoc/>
    public void OnEdit(WireNode box, Action<string> edit) => _edits[box.Number] = edit;

    /// <summary>
    /// Runs <paramref name="action"/> right away on the thread of the app, and from any other thread posts it there.
    /// </summary>
    public void RunOnUIThread(WireNode drawn, Action action) => thread.Run(action);

    /// <inheritdoc/>
    public void Focus(WireNode drawn) => Write(() => _writer.Focus(drawn.Number));

    /// <inheritdoc/>
    public void Clicked(int node) => Handler(_clicks, node, nameof(Clicked))();

    /// <inheritdoc/>
    public void ContextRequested(int node) => Handler(_contextRequests, node, nameof(ContextRequested))();

    /// <inheritdoc/>
    public void Edited(int node, string text) {
        Action<string> edit = Handler(_edits, node, nameof(Edited));
        _boxTexts[node] = text;
        edit(text);
    }

    /// <inheritdoc/>
    public void PopUpClosed(int node) => Handler(_closings, node, nameof(PopUpClosed))();

    /// <inheritdoc/>
    public void StripMeasured(int node, MeasuredStrip measurement) =>
        Handler(_strips, node, nameof(StripMeasured)).Measure(measurement);

    /// <inheritdoc/>
    public void StripPressed(int node, PointerButton button, StripPoint point, int clickCount) =>
        Handler(_strips, node, nameof(StripPressed)).Strip.Press(button, point, clickCount);

    /// <inheritdoc/>
    public void StripMoved(int node, StripPoint point, bool leftButtonDown) =>
        Handler(_strips, node, nameof(StripMoved)).Strip.Move(point, leftButtonDown);

    /// <inheritdoc/>
    public void StripReleased(int node, PointerButton button, StripPoint point) =>
        Handler(_strips, node, nameof(StripReleased)).Strip.Release(button, point);

    /// <inheritdoc/>
    public void StripCaptureLost(int node) => Handler(_strips, node, nameof(StripCaptureLost)).Strip.LoseCapture();

    /// <summary>
    /// The numbers of <paramref name="nodes"/>, in their order.
    /// </summary>
    private static List<int> Numbers(IEnumerable<WireNode> nodes) => [.. nodes.Select(static node => node.Number)];

    /// <summary>
    /// What <paramref name="handlers"/> holds for <paramref name="node"/>, which the report
    /// <paramref name="report"/> is of.
    /// </summary>
    /// <exception cref="InvalidDataException">The report is of a node that takes no such report.</exception>
    private static T Handler<T>(Dictionary<int, T> handlers, int node, string report) where T : class =>
        handlers.GetValueOrDefault(node)
        ?? throw new InvalidDataException($"The renderer sent {report} of node {node}, which takes no such report");

    /// <summary>
    /// Makes a node with the next number and writes its making with <paramref name="make"/>, which takes the number.
    /// </summary>
    private WireNode Make(Action<int> make) {
        WireNode node = new(++_lastNode);
        Write(() => make(node.Number));
        return node;
    }

    /// <summary>
    /// Runs <paramref name="write"/>, which writes operations for the next update, and has that update go out at the
    /// end of the turn of the thread of the app.
    /// </summary>
    private void Write(Action write) {
        write();

        if (_updatePending) {
            return;
        }

        _updatePending = true;
        thread.Post(SendUpdate);
    }

    /// <summary>
    /// Writes the places of the tab strips that changed and hands the renderer the update.
    /// </summary>
    private void SendUpdate() {
        _updatePending = false;
        _stripsToPlace.ToList().ForEach(strip => strip.WritePlaces(_writer));
        _stripsToPlace.Clear();
        apply(_writer.Take());
    }
}