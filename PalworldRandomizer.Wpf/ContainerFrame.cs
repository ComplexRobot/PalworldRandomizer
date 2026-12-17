using System.Windows;
using System.Windows.Controls;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// A drawn container: a frame in the look of the container's role around a grid that puts the drawn children side by
/// side, one under another or as layers, inside a scroll viewer when the container scrolls. The looks of the roles are
/// in <see cref="RoleTable"/>.
/// </summary>
internal sealed class ContainerFrame : Border {
    /// <summary>
    /// The grid that holds the drawn children.
    /// </summary>
    private readonly Grid _cells = new();

    /// <summary>
    /// The space between two children side by side or one under another.
    /// </summary>
    private readonly double _spacing;

    /// <summary>
    /// An empty frame in the look of <paramref name="role"/> for children in <paramref name="direction"/>, which
    /// scrolls along that direction when <paramref name="scrolls"/> is true.
    /// </summary>
    public ContainerFrame(ElementRole role, ContainerDirection direction, bool scrolls) {
        Child = scrolls ? Scrolling(_cells, direction) : _cells;
        RoleTable.StyleContainer(role, this);
        _spacing = RoleTable.Spacing(role, direction);
    }

    /// <summary>
    /// Puts <paramref name="children"/> into the grid in <paramref name="direction"/>, in their order and in place of
    /// the children before.
    /// </summary>
    public void Show(ContainerDirection direction, IReadOnlyList<(FrameworkElement Drawn, bool Fills)> children) {
        _cells.Children.Clear();
        _cells.ColumnDefinitions.Clear();
        _cells.RowDefinitions.Clear();

        for (int index = 0; index < children.Count; index++) {
            Place(children[index].Drawn, children[index].Fills, index, direction);
        }
    }

    /// <summary>
    /// A scroll viewer around <paramref name="grid"/> that scrolls along <paramref name="direction"/>, across for a
    /// horizontal container and down for the others, and shows its scroll bar only when the grid does not fit.
    /// </summary>
    private static ScrollViewer Scrolling(Grid grid, ContainerDirection direction) {
        bool across = direction == ContainerDirection.Horizontal;
        return new() {
            Content = grid,
            HorizontalScrollBarVisibility = across ? ScrollBarVisibility.Auto : ScrollBarVisibility.Disabled,
            VerticalScrollBarVisibility = across ? ScrollBarVisibility.Disabled : ScrollBarVisibility.Auto,
        };
    }

    /// <summary>
    /// Adds <paramref name="drawn"/> to the grid as the child at <paramref name="index"/>. Side by side or one under
    /// another, it gets a column or row of its own that takes the free space when it <paramref name="fills"/> and fits
    /// its size otherwise, with the spacing before it unless it is the first; side by side, it is centered from top to
    /// bottom. As a layer, it takes the grid's one cell.
    /// </summary>
    private void Place(FrameworkElement drawn, bool fills, int index, ContainerDirection direction) {
        GridLength length = fills ? new(1, GridUnitType.Star) : GridLength.Auto;
        double gap = index == 0 ? 0 : _spacing;
        _cells.Children.Add(drawn);

        if (direction == ContainerDirection.Horizontal) {
            _cells.ColumnDefinitions.Add(new() { Width = length });
            Grid.SetColumn(drawn, index);
            drawn.Margin = new(gap, 0, 0, 0);
            drawn.VerticalAlignment = VerticalAlignment.Center;
        } else if (direction == ContainerDirection.Vertical) {
            _cells.RowDefinitions.Add(new() { Height = length });
            Grid.SetRow(drawn, index);
            drawn.Margin = new(0, gap, 0, 0);
        }
    }
}