using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// The tab strip: its entries in order, the selected tab and the place of each entry. A UI draws the entries at their
/// places and reports what the pointer does in the strip.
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
    /// Raised when the window is to switch between maximized and normal.
    /// </summary>
    event EventHandler? WindowSwitchRequested;

    /// <summary>
    /// The entries in their order: the tabs and the Undo items, then the plus.
    /// </summary>
    IReadOnlyList<StripEntry> Entries { get; }

    /// <summary>
    /// The selected tab.
    /// </summary>
    ITabViewModel SelectedTab { get; }

    /// <summary>
    /// The place of each entry, in the order of <see cref="Entries"/>, for the last measurement.
    /// </summary>
    IReadOnlyList<EntryPlace> Places { get; }

    /// <summary>
    /// The height of all rows of the strip, for the last measurement.
    /// </summary>
    double Height { get; }

    /// <summary>
    /// Takes what the UI measured of the strip.
    /// </summary>
    void Measure(StripMeasurement measurement);

    /// <summary>
    /// Takes a press of <paramref name="button"/> at <paramref name="point"/> on <paramref name="entry"/>, or on no
    /// entry when it is null.
    /// </summary>
    void Press(PointerButton button, StripPoint point, StripEntry? entry);

    /// <summary>
    /// Takes a press on the close button of <paramref name="entry"/>.
    /// </summary>
    void PressCloseButton(StripEntry entry);

    /// <summary>
    /// Takes a move of the pointer to <paramref name="point"/> over <paramref name="entry"/>, or over no entry when it
    /// is null, with whether the left button is down.
    /// </summary>
    void Move(StripPoint point, StripEntry? entry, bool leftButtonDown);

    /// <summary>
    /// Takes the release of a pointer button at <paramref name="point"/> over <paramref name="entry"/>, or over no
    /// entry when it is null.
    /// </summary>
    void Release(StripPoint point, StripEntry? entry);

    /// <summary>
    /// Takes the loss of the pointer capture that the UI took on <see cref="DragStarted"/>.
    /// </summary>
    void LoseCapture();

    /// <summary>
    /// Takes a click of the middle button on <paramref name="entry"/>.
    /// </summary>
    void MiddleClick(StripEntry entry);

    /// <summary>
    /// Takes a double-click in the strip, with whether it hit empty strip space: no entry, no button, not the app icon
    /// and not the content at the right end of the first row.
    /// </summary>
    void DoubleClick(bool onEmptySpace);
}