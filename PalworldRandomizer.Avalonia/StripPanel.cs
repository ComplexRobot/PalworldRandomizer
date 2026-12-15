using Avalonia;
using Avalonia.Controls;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// The panel of the tab strip's entries and of the content at the two ends of its first row. It holds one
/// <see cref="StripEntryView"/> per entry of an <see cref="ITabStrip"/>, hands the strip the size each one needs, the
/// panel's width, the room for the window buttons and the widths of the two contents, and puts each entry at the place
/// that the strip gives it. It puts the leading content right after the room for the window buttons and the trailing
/// content at the left side that the strip gives it.
/// </summary>
public sealed class StripPanel : Panel {
    /// <summary>
    /// The strip and the two contents that the panel shows, once <see cref="Show"/> has handed them in.
    /// </summary>
    private ShownStrip? shown;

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
    /// The views of the entries among the children, in the strip's order.
    /// </summary>
    private IEnumerable<StripEntryView> EntryViews => Children.OfType<StripEntryView>();

    /// <summary>
    /// Shows the entries of <paramref name="strip"/> with <paramref name="leading"/> and <paramref name="trailing"/>,
    /// two of the panel's children, at the two ends of the first row, and follows the strip's changes from now on.
    /// </summary>
    public void Show(ITabStrip strip, Control leading, Control trailing) {
        shown = new(strip, leading, trailing);
        strip.Changed += (_, _) => ShowEntries(strip);
        ShowEntries(strip);
    }

    /// <summary>
    /// Measures the entries and both contents within the panel's width, hands the strip what it needs for the places
    /// of the entries, and asks for that width and the height of the strip's rows.
    /// </summary>
    protected override Size MeasureOverride(Size availableSize) {
        Children.ToList().ForEach(child => child.Measure(availableSize.WithHeight(double.PositiveInfinity)));
        double width = double.IsFinite(availableSize.Width) ? availableSize.Width : 0;

        if (shown is not { } current) {
            return new(width, 0);
        }

        current.Strip.Measure(new(
            availableSize.Width,
            [.. EntryViews.Select(view => new EntrySize(view.DesiredSize.Width, view.DesiredSize.Height))],
            WindowButtonsRoom.Left,
            WindowButtonsRoom.Right,
            current.Leading.DesiredSize.Width,
            current.Trailing.DesiredSize.Width));
        return new(width, current.Strip.Height);
    }

    /// <summary>
    /// Puts the leading content right after the room for the window buttons and the trailing content at the left side
    /// that the strip gives it, both at the top, and each entry at the place that the strip gives it.
    /// </summary>
    protected override Size ArrangeOverride(Size finalSize) {
        if (shown is { } current) {
            current.Leading.Arrange(new(new Point(WindowButtonsRoom.Left, 0), current.Leading.DesiredSize));
            current.Trailing.Arrange(new(new Point(current.Strip.TrailingLeft, 0), current.Trailing.DesiredSize));
            EntryViews.Zip(current.Strip.Places).ToList().ForEach(pair =>
                pair.First.Arrange(new(pair.Second.Left, pair.Second.Top, pair.Second.Width, pair.Second.Height)));
        }

        return finalSize;
    }

    /// <summary>
    /// Puts a view of each entry of <paramref name="strip"/> before the two contents in the strip's order, keeping the
    /// views of the entries that stay, and marks the view of each entry that the strip says is the selected tab's.
    /// </summary>
    private void ShowEntries(ITabStrip strip) {
        List<StripEntryView> wanted = [.. strip.Entries.Select(ViewOf)];
        EntryViews.Except(wanted).ToList().ForEach(view => Children.Remove(view));
        wanted.Select((view, index) => (View: view, Index: index)).ToList()
            .ForEach(place => Place(place.View, place.Index));
        wanted.ForEach(view => view.IsSelected = strip.IsSelected(view.Entry));
        InvalidateMeasure();
    }

    /// <summary>
    /// The view of <paramref name="entry"/>, made the first time the entry is shown.
    /// </summary>
    private StripEntryView ViewOf(StripEntry entry) =>
        EntryViews.FirstOrDefault(view => view.Entry == entry) ?? new(entry);

    /// <summary>
    /// Puts <paramref name="view"/> at <paramref name="index"/> of the children, by taking it out first when it is
    /// shown elsewhere.
    /// </summary>
    private void Place(StripEntryView view, int index) {
        if (Children.IndexOf(view) != index) {
            Children.Remove(view);
            Children.Insert(index, view);
        }
    }

    /// <summary>
    /// The strip that the panel shows, with the two children that hold the content at the ends of its first row.
    /// </summary>
    /// <param name="Strip">The strip whose entries the panel shows and which gives their places.</param>
    /// <param name="Leading">The child that holds the content before the first tab.</param>
    /// <param name="Trailing">The child that holds the content at the right end of the first row.</param>
    private sealed record ShownStrip(ITabStrip Strip, Control Leading, Control Trailing);
}