using System.IO;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Windows;

/// <summary>
/// Turns an <see cref="Element"/> of the window's tree into a WPF element by its kind, through
/// <see cref="Drawings"/>. Each drawn element follows the <see cref="Element.Changed"/> event of its element on the
/// UI thread. The looks of the roles of the kinds drawn here are in <see cref="RoleTable"/>.
/// </summary>
internal sealed class ElementRenderer {
    /// <summary>
    /// The folder beside the executable that holds the pictures that <see cref="PictureElement.Name"/> names.
    /// </summary>
    private const string PictureFolder = "Resources";

    /// <summary>
    /// The drawing function of each kind of element, by the element's type. A drawing function takes the element and
    /// a function that draws a child element, and returns the drawn element. It holds the window, containers, texts,
    /// symbols and pictures; more kinds can be added.
    /// </summary>
    public IDictionary<Type, Func<Element, Func<Element, FrameworkElement>, FrameworkElement>> Drawings { get; } =
        new Dictionary<Type, Func<Element, Func<Element, FrameworkElement>, FrameworkElement>> {
            [typeof(WindowElement)] = static (element, drawChild) => DrawWindow((WindowElement)element, drawChild),
            [typeof(ContainerElement)] = static (element, drawChild) =>
                DrawContainer((ContainerElement)element, drawChild),
            [typeof(TextElement)] = static (element, _) => DrawText((TextElement)element),
            [typeof(SymbolElement)] = static (element, _) => DrawSymbol((SymbolElement)element),
            [typeof(PictureElement)] = static (element, _) => DrawPicture((PictureElement)element),
        };

    /// <summary>
    /// Draws <paramref name="element"/> with the drawing function of its type, and keeps the drawn element shown while
    /// the element is shown and enabled while the element is enabled.
    /// </summary>
    /// <exception cref="KeyNotFoundException">
    /// The type of <paramref name="element"/> has no drawing function.
    /// </exception>
    public FrameworkElement Render(Element element) {
        FrameworkElement drawn = Drawings[element.GetType()](element, Render);
        KeepInStep(element, drawn, () => {
            drawn.Visibility = element.IsShown ? Visibility.Visible : RoleTable.HiddenVisibility(element.Role);
            drawn.IsEnabled = element.IsEnabled;
        });
        return drawn;
    }

    /// <summary>
    /// Runs <paramref name="show"/> now, and on the thread of <paramref name="drawn"/> after each change of
    /// <paramref name="element"/>.
    /// </summary>
    private static void KeepInStep(Element element, DispatcherObject drawn, Action show) {
        show();
        element.Changed += (_, _) => drawn.Dispatcher.Invoke(show);
    }

    /// <summary>
    /// The app's window, with the title of <paramref name="window"/> and its content drawn by
    /// <paramref name="drawChild"/>.
    /// </summary>
    private static MainWindow DrawWindow(WindowElement window, Func<Element, FrameworkElement> drawChild) {
        MainWindow drawn = new() { Content = drawChild(window.Content) };
        KeepInStep(window, drawn, () => drawn.Title = window.Title);
        return drawn;
    }

    /// <summary>
    /// A frame with the look of the container's role around a grid that puts the children drawn by
    /// <paramref name="drawChild"/> in the container's direction, inside a scroll viewer when the container scrolls.
    /// Each child keeps the element it was drawn as while it stays in the container.
    /// </summary>
    private static Border DrawContainer(ContainerElement container, Func<Element, FrameworkElement> drawChild) {
        Grid grid = new();
        Border frame = new() { Child = container.Scrolls ? Scrolling(grid, container.Direction) : grid };
        RoleTable.StyleContainer(container.Role, frame);
        double spacing = RoleTable.Spacing(container.Role, container.Direction);
        Dictionary<Element, FrameworkElement> drawnChildren = [];
        KeepInStep(container, frame, () => {
            Dictionary<Element, FrameworkElement> previous = drawnChildren;
            drawnChildren = container.Children.ToDictionary(static child => child,
                child => previous.GetValueOrDefault(child) ?? drawChild(child));
            grid.Children.Clear();
            grid.ColumnDefinitions.Clear();
            grid.RowDefinitions.Clear();

            for (int index = 0; index < container.Children.Count; index++) {
                Element child = container.Children[index];
                Place(grid, drawnChildren[child], child.Fills, index, container.Direction, index == 0 ? 0 : spacing);
            }
        });
        return frame;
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
    /// Adds <paramref name="drawn"/> to <paramref name="grid"/> as the child at <paramref name="index"/>. Side by side
    /// or one under another, it gets a column or row of its own that takes the free space when it
    /// <paramref name="fills"/> and fits its size otherwise, and <paramref name="gap"/> before it; side by side, it is
    /// centered from top to bottom. As a layer, it takes the grid's one cell.
    /// </summary>
    private static void Place(Grid grid, FrameworkElement drawn, bool fills, int index, ContainerDirection direction,
        double gap) {
        GridLength length = fills ? new(1, GridUnitType.Star) : GridLength.Auto;
        grid.Children.Add(drawn);

        if (direction == ContainerDirection.Horizontal) {
            grid.ColumnDefinitions.Add(new() { Width = length });
            Grid.SetColumn(drawn, index);
            drawn.Margin = new(gap, 0, 0, 0);
            drawn.VerticalAlignment = VerticalAlignment.Center;
        } else if (direction == ContainerDirection.Vertical) {
            grid.RowDefinitions.Add(new() { Height = length });
            Grid.SetRow(drawn, index);
            drawn.Margin = new(0, gap, 0, 0);
        }
    }

    /// <summary>
    /// A frame with the look of the text's role around the text, trimmed with an ellipsis where it does not fit.
    /// </summary>
    private static Border DrawText(TextElement element) {
        TextBlock text = new() { TextTrimming = TextTrimming.CharacterEllipsis };
        Border frame = new() { Child = text };
        RoleTable.StyleText(element.Role, frame, text);
        KeepInStep(element, text, () => text.Text = element.Text);
        return frame;
    }

    /// <summary>
    /// The symbol's character in the Fluent symbol font, with the look of the symbol's role.
    /// </summary>
    private static TextBlock DrawSymbol(SymbolElement element) {
        TextBlock symbol = new();
        symbol.SetResourceReference(TextBlock.FontFamilyProperty, MainWindow.SymbolFontKey);
        RoleTable.StyleSymbol(element.Role, symbol);
        KeepInStep(element, symbol, () => symbol.Text = element.Character);
        return symbol;
    }

    /// <summary>
    /// The picture that the element names, from <see cref="PictureFolder"/>, with the look of the picture's role.
    /// </summary>
    private static Image DrawPicture(PictureElement element) {
        Image picture = new();
        RenderOptions.SetBitmapScalingMode(picture, BitmapScalingMode.HighQuality);
        RoleTable.StylePicture(element.Role, picture);
        KeepInStep(element, picture, () => picture.Source =
            new BitmapImage(new Uri(Path.Combine(AppContext.BaseDirectory, PictureFolder, element.Name))));
        return picture;
    }
}