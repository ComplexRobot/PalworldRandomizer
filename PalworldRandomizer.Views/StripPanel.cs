using Avalonia;
using Avalonia.Controls;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Views;

/// <summary>
/// The panel of the tab strip's entries. It holds one <see cref="StripEntryView"/> per entry of an
/// <see cref="ITabStrip"/>, hands the strip the size each one needs, the panel's width and the room at the two ends of
/// the first row, and puts each entry at the place that the strip gives it.
/// </summary>
public sealed class StripPanel : Panel {
    /// <summary>
    /// The strip whose entries the panel shows, once <see cref="Show"/> has handed it in.
    /// </summary>
    private ITabStrip? strip;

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
    /// The width of the content before the first tab, in the first row.
    /// </summary>
    public double LeadingWidth {
        get;
        set {
            field = value;
            InvalidateMeasure();
        }
    }

    /// <summary>
    /// The width of the content at the right end of the first row.
    /// </summary>
    public double TrailingWidth {
        get;
        set {
            field = value;
            InvalidateMeasure();
        }
    }

    /// <summary>
    /// Shows the entries of <paramref name="shownStrip"/> and follows its changes from now on.
    /// </summary>
    public void Show(ITabStrip shownStrip) {
        strip = shownStrip;
        shownStrip.Changed += (_, _) => ShowEntries();
        ShowEntries();
    }

    /// <summary>
    /// The entry drawn at <paramref name="point"/> of the panel, or null when none is.
    /// </summary>
    public StripEntry? EntryAt(Point point) =>
        Children.OfType<StripEntryView>().FirstOrDefault(view => view.Bounds.Contains(point))?.Entry;

    /// <summary>
    /// Measures the entries within the panel's width, hands the strip what it needs for their places, and asks for
    /// that width and the height of the strip's rows.
    /// </summary>
    protected override Size MeasureOverride(Size availableSize) {
        Children.ToList().ForEach(child => child.Measure(availableSize.WithHeight(double.PositiveInfinity)));
        strip?.Measure(new(
            availableSize.Width,
            [.. Children.Select(child => new EntrySize(child.DesiredSize.Width, child.DesiredSize.Height))],
            WindowButtonsRoom.Left,
            WindowButtonsRoom.Right,
            LeadingWidth,
            TrailingWidth));
        return new(double.IsFinite(availableSize.Width) ? availableSize.Width : 0, strip?.Height ?? 0);
    }

    /// <summary>
    /// Puts each entry at the place that the strip gives it.
    /// </summary>
    protected override Size ArrangeOverride(Size finalSize) {
        if (strip != null) {
            Children.Zip(strip.Places).ToList().ForEach(pair =>
                pair.First.Arrange(new(pair.Second.Left, pair.Second.Top, pair.Second.Width, pair.Second.Height)));
        }

        return finalSize;
    }

    /// <summary>
    /// Puts a view of each of the strip's entries in the strip's order, keeping the views of the entries that stay,
    /// and marks the view of the selected tab.
    /// </summary>
    private void ShowEntries() {
        ITabStrip shown = strip!;
        List<StripEntryView> wanted = [.. shown.Entries.Select(ViewOf)];
        Children.Except(wanted).ToList().ForEach(view => Children.Remove(view));
        wanted.Select((view, index) => (View: view, Index: index)).ToList()
            .ForEach(place => Place(place.View, place.Index));
        wanted.ForEach(view => view.IsSelected = view.Entry.Tab == shown.SelectedTab);
        InvalidateMeasure();
    }

    /// <summary>
    /// The view of <paramref name="entry"/>, made the first time the entry is shown.
    /// </summary>
    private StripEntryView ViewOf(StripEntry entry) =>
        Children.OfType<StripEntryView>().FirstOrDefault(view => view.Entry == entry) ?? new(entry);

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
}