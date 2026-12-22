using System.Collections.Specialized;
using System.ComponentModel;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// The tab strip of a shell. It keeps one entry for each of the shell's entries, in the shell's order, with the plus
/// after them, and fills rows from the left with their places. It finds the entry under each point that a UI reports
/// from those places, and turns the pointer's acts into calls of the shell: a left press selects a tab, brings back
/// the tab of an Undo item or adds a tab, a press on a tab's X or a middle click on a tab closes it, and a drag moves
/// a tab. A double-click on empty strip space switches the window that holds the strip between maximized and normal.
/// </summary>
public sealed class TabStrip : ITabStrip {
    /// <summary>
    /// How far the pointer must move with the left button down before a press on a tab becomes a drag.
    /// </summary>
    private const double _dragThreshold = 4;

    /// <summary>
    /// The number of presses in a row that make a double-click. Every press whose count in the row is a multiple of
    /// it is one.
    /// </summary>
    private const int _doubleClickCount = 2;

    /// <summary>
    /// The shell whose entries the strip shows.
    /// </summary>
    private readonly IShellViewModel _shell;

    /// <summary>
    /// The plus after the last entry.
    /// </summary>
    private readonly StripEntry _plus = new(StripEntryKind.Plus, null, null);

    /// <summary>
    /// The entries in their order, the plus last.
    /// </summary>
    private List<StripEntry> _entries = [];

    /// <summary>
    /// The tab entry that the left button went down on, until the drag ends.
    /// </summary>
    private StripEntry? _pressedEntry;

    /// <summary>
    /// Where the left button went down on <see cref="_pressedEntry"/>.
    /// </summary>
    private StripPoint _pressPoint;

    /// <summary>
    /// True once the pointer has moved far enough for the press to be a drag.
    /// </summary>
    private bool _dragging;

    /// <summary>
    /// What the UI measured of the strip last.
    /// </summary>
    private StripMeasurement _lastMeasurement = new(0, [], 0, 0, 0, 0);

    /// <summary>
    /// The window that holds the strip, or null while no UI has connected one.
    /// </summary>
    private IMaximizableWindow? _window;

    /// <summary>
    /// Shows the entries of <paramref name="shell"/> and follows their changes and the shell's selected tab.
    /// </summary>
    public TabStrip(IShellViewModel shell) {
        _shell = shell;
        _entries = EntriesOfShell();
        ((INotifyCollectionChanged)shell.Entries).CollectionChanged += OnShellEntriesChanged;
        shell.PropertyChanged += OnShellChanged;
    }

    /// <inheritdoc/>
    public event EventHandler? Changed;

    /// <inheritdoc/>
    public event EventHandler? DragStarted;

    /// <inheritdoc/>
    public IReadOnlyList<StripEntry> Entries => _entries.AsReadOnly();

    /// <inheritdoc/>
    public IReadOnlyList<EntryPlace> Places { get; private set; } = [];

    /// <inheritdoc/>
    public double Height { get; private set; }

    /// <inheritdoc/>
    public double TrailingLeft => TrailingLeftOf(_lastMeasurement);

    /// <inheritdoc/>
    public bool IsSelected(StripEntry entry) => entry.Tab == _shell.SelectedTab;

    /// <inheritdoc/>
    public void Connect(IMaximizableWindow window) => _window = window;

    /// <inheritdoc/>
    public void Measure(StripMeasurement measurement) {
        _lastMeasurement = measurement;
        List<EntryPlace> places = PlacesFor(measurement);

        if (!places.SequenceEqual(Places)) {
            SetPlaces(places);
            Changed?.Invoke(this, EventArgs.Empty);
        }
    }

    /// <inheritdoc/>
    public void Press(PointerButton button, StripPoint point, int clickCount) {
        EndDrag();

        if (button != PointerButton.Left) {
            return;
        }

        if (EntryAt(point) is { } entry) {
            Choose(entry);
            NotePress(entry, point);
        } else if (clickCount % _doubleClickCount == 0 && !IsOnFirstRowEnds(point)) {
            SwitchWindow();
        }
    }

    /// <inheritdoc/>
    public void Choose(StripEntry entry) {
        switch (entry) {
            case { Tab: { } tab }:
                _shell.SelectedTab = tab;
                break;
            case { ClosedTab: { } closedTab }:
                _shell.RestoreTabCommand.Execute(closedTab);
                break;
            default:
                _shell.NewTabCommand.Execute(null);
                break;
        }
    }

    /// <inheritdoc/>
    public void PressCloseButton(StripEntry entry) {
        EndDrag();
        Close(entry);
    }

    /// <inheritdoc/>
    public void Move(StripPoint point, bool leftButtonDown) {
        if (!leftButtonDown) {
            EndDrag();
            return;
        }

        if (_pressedEntry != null && !_dragging && Distance(point, _pressPoint) >= _dragThreshold) {
            _dragging = true;
            DragStarted?.Invoke(this, EventArgs.Empty);
        }

        if (_dragging && EntryAt(point) is { } entry) {
            DragTo(point, entry);
        }
    }

    /// <inheritdoc/>
    public void Release(PointerButton button, StripPoint point) {
        if (button == PointerButton.Middle && EntryAt(point) is { } entry) {
            Close(entry);
        }

        EndDrag();
    }

    /// <inheritdoc/>
    public void LoseCapture() => EndDrag();

    /// <summary>
    /// Ends the drag when its tab is no longer among the shell's entries, drops the places of the entries that left
    /// the strip, and shows the shell's entries.
    /// </summary>
    private void OnShellEntriesChanged(object? sender, NotifyCollectionChangedEventArgs change) {
        _entries = EntriesOfShell();

        if (_pressedEntry != null && !_entries.Contains(_pressedEntry)) {
            EndDrag();
        }

        SetPlaces([.. Places.Where(place => _entries.Contains(place.Entry))]);
        Changed?.Invoke(this, EventArgs.Empty);
    }

    /// <summary>
    /// Takes <paramref name="places"/> as the places of the entries, and the bottom of the lowest as the strip's
    /// height.
    /// </summary>
    private void SetPlaces(List<EntryPlace> places) {
        Places = places.AsReadOnly();
        Height = places.Select(place => place.Top + place.Height).DefaultIfEmpty().Max();
    }

    /// <summary>
    /// Tells of the change when the shell selects another tab.
    /// </summary>
    private void OnShellChanged(object? sender, PropertyChangedEventArgs change) {
        if (change.PropertyName == nameof(IShellViewModel.SelectedTab)) {
            Changed?.Invoke(this, EventArgs.Empty);
        }
    }

    /// <summary>
    /// The entries of the shell's entries in the shell's order, keeping the entries that stay, and the plus last.
    /// </summary>
    private List<StripEntry> EntriesOfShell() => [.. _shell.Entries.Select(EntryOf), _plus];

    /// <summary>
    /// The entry that stands for <paramref name="shellEntry"/>, made the first time the shell's entry is shown.
    /// </summary>
    private StripEntry EntryOf(object shellEntry) =>
        _entries.FirstOrDefault(entry => entry.Tab == shellEntry || entry.ClosedTab == shellEntry)
            ?? NewEntry(shellEntry);

    /// <summary>
    /// A new entry for the shell's tab or Undo item <paramref name="shellEntry"/>.
    /// </summary>
    private static StripEntry NewEntry(object shellEntry) => shellEntry switch {
        ITabViewModel tab => new(StripEntryKind.Tab, tab, null),
        IClosedTabViewModel closedTab => new(StripEntryKind.ClosedTab, null, closedTab),
        _ => throw new ArgumentOutOfRangeException(nameof(shellEntry), shellEntry, null),
    };

    /// <summary>
    /// The place of each entry, in the order of the entries, for <paramref name="measurement"/>: right after the entry
    /// before it while it fits in that row, or else at the start of the next row. The first row starts in from the
    /// left by the room for the window buttons and the content before the first tab, and ends in from the right by the
    /// room and the content at the right end. The other rows take the whole width. A first row too short for its first
    /// entry stays empty, and an entry wider than the strip takes a row alone.
    /// </summary>
    private List<EntryPlace> PlacesFor(StripMeasurement measurement) {
        List<EntryPlace> places = [];
        double left = measurement.WindowButtonsLeft + measurement.LeadingWidth;
        double top = 0;
        double rowEnd = TrailingLeftOf(measurement);
        double rowHeight = 0;
        bool firstRow = true;

        foreach ((StripEntry entry, EntrySize size) in _entries.Zip(measurement.EntrySizes)) {
            if (left + size.Width > rowEnd && (firstRow || left > 0)) {
                top += rowHeight > 0 ? rowHeight : size.Height;
                left = 0;
                rowEnd = measurement.Width;
                rowHeight = 0;
                firstRow = false;
            }

            places.Add(new(entry, left, top, size.Width, size.Height));
            left += size.Width;
            rowHeight = Math.Max(rowHeight, size.Height);
        }

        return places;
    }

    /// <summary>
    /// Notes the press on <paramref name="entry"/> at <paramref name="point"/> as the possible start of a drag, which
    /// only a tab takes.
    /// </summary>
    private void NotePress(StripEntry entry, StripPoint point) {
        if (entry.Tab is not null) {
            _pressedEntry = entry;
            _pressPoint = point;
        }
    }

    /// <summary>
    /// Closes the tab of <paramref name="entry"/>, which leaves its Undo item in its place. Only a tab closes.
    /// </summary>
    private void Close(StripEntry entry) {
        if (entry.Tab is { } tab) {
            _shell.CloseTabCommand.Execute(tab);
        }
    }

    /// <summary>
    /// Switches the window that holds the strip from maximized to normal or from normal to maximized, and does nothing
    /// while no UI has connected a window.
    /// </summary>
    private void SwitchWindow() => _window?.IsMaximized = !_window.IsMaximized;

    /// <summary>
    /// The entry whose place holds <paramref name="point"/>, or null when none does.
    /// </summary>
    private StripEntry? EntryAt(StripPoint point) => Places
        .Where(place => Spans(place.Left, place.Width, point.Left) && Spans(place.Top, place.Height, point.Top))
        .Select(place => place.Entry)
        .FirstOrDefault();

    /// <summary>
    /// Whether <paramref name="point"/> lies in the first row on the content before the first tab or on the content
    /// at the right end, which take the widths of the last measurement inside the room for the window buttons.
    /// </summary>
    private bool IsOnFirstRowEnds(StripPoint point) => Spans(0, FirstRowHeight(), point.Top)
        && (Spans(_lastMeasurement.WindowButtonsLeft, _lastMeasurement.LeadingWidth, point.Left)
            || Spans(TrailingLeft, _lastMeasurement.TrailingWidth, point.Left));

    /// <summary>
    /// The left side of the content at the right end of the first row for <paramref name="measurement"/>, which is
    /// also where the first row's room for entries ends.
    /// </summary>
    private static double TrailingLeftOf(StripMeasurement measurement) =>
        measurement.Width - measurement.WindowButtonsRight - measurement.TrailingWidth;

    /// <summary>
    /// The height of the first row: the top of the second row, or the height of the strip when it has one row.
    /// </summary>
    private double FirstRowHeight() => Places.Select(place => place.Top).Where(top => top > 0).DefaultIfEmpty(Height)
        .Min();

    /// <summary>
    /// Whether <paramref name="value"/> lies in the span that starts at <paramref name="start"/> and is
    /// <paramref name="length"/> long, its start included and its end left out.
    /// </summary>
    private static bool Spans(double start, double length, double value) => value >= start && value < start + length;

    /// <summary>
    /// Ends the drag, and the press that may still become one, so that no later move moves a tab.
    /// </summary>
    private void EndDrag() {
        _pressedEntry = null;
        _dragging = false;
    }

    /// <summary>
    /// Moves the dragged tab before or after <paramref name="target"/>, by the half of the entry that
    /// <paramref name="point"/> is in, or to the last place when the target is the plus.
    /// </summary>
    private void DragTo(StripPoint point, StripEntry target) {
        if (_pressedEntry is not { Tab: { } tab } || target == _pressedEntry) {
            return;
        }

        int dragged = _entries.IndexOf(_pressedEntry);
        int slot = _entries.IndexOf(target) + (IsRightOfMiddle(point, target) ? 1 : 0);
        int index = slot > dragged ? slot - 1 : slot;

        if (index != dragged) {
            _shell.MoveTab(tab, index);
        }
    }

    /// <summary>
    /// Whether <paramref name="point"/> lies in the right half of the place of <paramref name="target"/>, which is
    /// never so for the plus.
    /// </summary>
    private bool IsRightOfMiddle(StripPoint point, StripEntry target) => target.Kind != StripEntryKind.Plus
        && Places.Any(place => place.Entry == target && point.Left >= place.Left + place.Width / 2);

    /// <summary>
    /// The larger of the horizontal and the vertical distance between <paramref name="first"/> and
    /// <paramref name="second"/>.
    /// </summary>
    private static double Distance(StripPoint first, StripPoint second) =>
        Math.Max(Math.Abs(first.Left - second.Left), Math.Abs(first.Top - second.Top));
}