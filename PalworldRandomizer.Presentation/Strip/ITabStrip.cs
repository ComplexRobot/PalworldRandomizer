using PalworldRandomizer.Presentation.Input;

namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// The tab strip: its entries in order, which entry is the selected tab's and the place of each entry. A UI draws the
/// entries at their places and reports the pointer's presses, moves and releases in the strip, and the strip works
/// out what they mean.
/// </summary>
public interface ITabStrip {
    /// <summary>
    /// Raised when the entries, the selected tab or the places change.
    /// </summary>
    event EventHandler? Changed;

    /// <summary>
    /// Raised when a press on a tab has become a drag, so that the UI captures the pointer until the drag ends.
    /// </summary>
    event EventHandler? DragStarted;

    /// <summary>
    /// The entries in their order: the tabs and the Undo items, then the plus.
    /// </summary>
    IReadOnlyList<StripEntry> Entries { get; }

    /// <summary>
    /// The place of each entry, in the order of <see cref="Entries"/>, for the last measurement. The place of an entry
    /// leaves when the entry leaves the strip, and an entry that came after the last measurement has no place yet.
    /// </summary>
    IReadOnlyList<EntryPlace> Places { get; }

    /// <summary>
    /// The height of all rows of the strip, for the last measurement.
    /// </summary>
    double Height { get; }

    /// <summary>
    /// The left side of the content at the right end of the first row, for the last measurement: in from the strip's
    /// right side by the room for the window buttons and the content's width.
    /// </summary>
    double TrailingLeft { get; }

    /// <summary>
    /// Whether <paramref name="entry"/> is the entry of the selected tab.
    /// </summary>
    bool IsSelected(StripEntry entry);

    /// <summary>
    /// Takes the window that holds the strip, which a double-click on empty strip space switches between maximized
    /// and normal from now on.
    /// </summary>
    void Connect(IMaximizableWindow window);

    /// <summary>
    /// Takes what the UI measured of the strip.
    /// </summary>
    void Measure(StripMeasurement measurement);

    /// <summary>
    /// Takes a press of <paramref name="button"/> at <paramref name="point"/>, which is press number
    /// <paramref name="clickCount"/> in a row at that point as the UI counts them. A press that a button inside the
    /// strip took does not come here.
    /// </summary>
    void Press(PointerButton button, StripPoint point, int clickCount);

    /// <summary>
    /// Does what a left press on <paramref name="entry"/> does, but starts no drag: selects its tab, brings back the
    /// tab of an Undo item or adds a tab for the plus.
    /// </summary>
    void Choose(StripEntry entry);

    /// <summary>
    /// Takes a press on the close button of <paramref name="entry"/>.
    /// </summary>
    void PressCloseButton(StripEntry entry);

    /// <summary>
    /// Takes a move of the pointer to <paramref name="point"/>, with whether the left button is down.
    /// </summary>
    void Move(StripPoint point, bool leftButtonDown);

    /// <summary>
    /// Takes the release of <paramref name="button"/> at <paramref name="point"/>.
    /// </summary>
    void Release(PointerButton button, StripPoint point);

    /// <summary>
    /// Takes the loss of the pointer capture that the UI took on <see cref="DragStarted"/>.
    /// </summary>
    void LoseCapture();
}