using Avalonia;
using Avalonia.Controls;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// The panel of the tab strip's entries and of the content at the two ends of its first row. It holds the drawn
/// entries it is given, in the order of the entries of an <see cref="ITabStrip"/>, hands the strip the size each one
/// needs, the panel's width, the room for the window buttons and the widths of the two contents, and puts each drawn
/// entry at the place that the strip gives its entry. It puts the leading content right after the room for the window
/// buttons and the trailing content at the left side that the strip gives it.
/// </summary>
public sealed class StripEntriesPanel : Panel {
    /// <summary>
    /// The strip and the two contents that the panel shows, once <see cref="Show"/> has handed them in.
    /// </summary>
    private ShownStrip? _shown;

    /// <summary>
    /// The drawn entries among the children, in the strip's order.
    /// </summary>
    private IReadOnlyList<Control> _entries = [];

    /// <summary>
    /// The room to keep free for the window buttons at the two ends of the first row, as its left and right sides.
    /// </summary>
    public Thickness WindowButtonsRoom {
        get;
        set {
            field = value;
            InvalidateMeasure();
        }
    }

    /// <summary>
    /// Takes <paramref name="strip"/> as the strip that the panel hands its measurements to and takes the places of its
    /// entries from, with <paramref name="leading"/> and <paramref name="trailing"/>, two of the panel's children, at
    /// the two ends of the first row.
    /// </summary>
    public void Show(ITabStrip strip, Control leading, Control trailing) {
        _shown = new(strip, leading, trailing);
        InvalidateMeasure();
    }

    /// <summary>
    /// Puts <paramref name="shownEntries"/> into the panel before the two contents, in their order and in place of its
    /// drawn entries before. The two contents stay among the children.
    /// </summary>
    public void ShowEntries(IReadOnlyList<Control> shownEntries) {
        Children.RemoveAll(_entries);
        _entries = shownEntries;
        Children.InsertRange(0, _entries);
        InvalidateMeasure();
    }

    /// <summary>
    /// Measures the entries and both contents within the panel's width, hands the strip what it needs for the places
    /// of the entries, and asks for that width and the height of the strip's rows.
    /// </summary>
    protected override Size MeasureOverride(Size availableSize) {
        Children.ToList().ForEach(child => child.Measure(availableSize.WithHeight(double.PositiveInfinity)));
        double width = double.IsFinite(availableSize.Width) ? availableSize.Width : 0;

        if (_shown is not { } current) {
            return new(width, 0);
        }

        current.Strip.Measure(new(
            availableSize.Width,
            [.. _entries.Select(entry => new EntrySize(entry.DesiredSize.Width, entry.DesiredSize.Height))],
            WindowButtonsRoom.Left,
            WindowButtonsRoom.Right,
            current.Leading.DesiredSize.Width,
            current.Trailing.DesiredSize.Width));
        return new(width, current.Strip.Height);
    }

    /// <summary>
    /// Puts the leading content right after the room for the window buttons and the trailing content at the left side
    /// that the strip gives it, both at the top, and each drawn entry at the place that the strip gives its entry.
    /// </summary>
    protected override Size ArrangeOverride(Size finalSize) {
        if (_shown is { } current) {
            current.Leading.Arrange(new(new Point(WindowButtonsRoom.Left, 0), current.Leading.DesiredSize));
            current.Trailing.Arrange(new(new Point(current.Strip.TrailingLeft, 0), current.Trailing.DesiredSize));
            _entries.Zip(current.Strip.Places).ToList().ForEach(pair =>
                pair.First.Arrange(new(pair.Second.Left, pair.Second.Top, pair.Second.Width, pair.Second.Height)));
        }

        return finalSize;
    }

    /// <summary>
    /// The strip that the panel shows, with the two children that hold the content at the ends of its first row.
    /// </summary>
    /// <param name="Strip">The strip whose entries the panel shows and which gives their places.</param>
    /// <param name="Leading">The child that holds the content before the first tab.</param>
    /// <param name="Trailing">The child that holds the content at the right end of the first row.</param>
    private sealed record ShownStrip(ITabStrip Strip, Control Leading, Control Trailing);
}