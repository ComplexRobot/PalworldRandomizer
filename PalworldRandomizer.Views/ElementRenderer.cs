using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Layout;
using Avalonia.Media;
using Avalonia.Media.Imaging;
using Avalonia.Platform;
using Avalonia.Threading;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Views;

/// <summary>
/// Turns an <see cref="Element"/> of the window's tree into an Avalonia control by its kind, through
/// <see cref="Drawings"/>. Each drawn control follows the <see cref="Element.Changed"/> event of its element on the UI
/// thread. The looks of the roles of the kinds drawn here are in <see cref="RoleTable"/>.
/// </summary>
public sealed class ElementRenderer {
    /// <summary>
    /// The address of the resources of the assembly that holds this class.
    /// </summary>
    private static readonly string ResourceFolder =
        $"avares://{typeof(ElementRenderer).Assembly.GetName().Name}/Resources/";

    /// <summary>
    /// The address of the Fluent symbol font, in the folder <c>Fonts</c> of the resources.
    /// </summary>
    private static readonly string SymbolFontAddress = ResourceFolder + "Fonts#FluentSystemIcons-Regular";

    /// <summary>
    /// How a container puts a drawn child in its grid, by the container's direction, given the size of the child's
    /// column or row. Side by side, the child gets the next column and is centered from top to bottom; one under
    /// another, it gets the next row; as a layer, it takes the grid's one cell.
    /// </summary>
    private static readonly IReadOnlyDictionary<ContainerDirection, Action<Grid, Control, GridLength>> Placements =
        new Dictionary<ContainerDirection, Action<Grid, Control, GridLength>> {
            [ContainerDirection.Horizontal] = static (grid, drawn, length) => {
                Grid.SetColumn(drawn, grid.ColumnDefinitions.Count);
                grid.ColumnDefinitions.Add(new(length));
                drawn.VerticalAlignment = VerticalAlignment.Center;
            },
            [ContainerDirection.Vertical] = static (grid, drawn, length) => {
                Grid.SetRow(drawn, grid.RowDefinitions.Count);
                grid.RowDefinitions.Add(new(length));
            },
            [ContainerDirection.Layers] = static (_, _, _) => { },
        };

    /// <summary>
    /// The drawing function of each kind of element, by the element's type. A drawing function takes the element and
    /// a function that draws a child element, and returns the drawn control. It holds containers, texts, symbols and
    /// pictures; more kinds can be added.
    /// </summary>
    public IDictionary<Type, Func<Element, Func<Element, Control>, Control>> Drawings { get; } =
        new Dictionary<Type, Func<Element, Func<Element, Control>, Control>> {
            [typeof(ContainerElement)] = static (element, drawChild) =>
                DrawContainer((ContainerElement)element, drawChild),
            [typeof(TextElement)] = static (element, _) => DrawText((TextElement)element),
            [typeof(SymbolElement)] = static (element, _) => DrawSymbol((SymbolElement)element),
            [typeof(PictureElement)] = static (element, _) => DrawPicture((PictureElement)element),
        };

    /// <summary>
    /// Draws <paramref name="element"/> with the drawing function of its type, and keeps the drawn control shown while
    /// the element is shown and enabled while the element is enabled. Throws <see cref="KeyNotFoundException"/> when
    /// <see cref="Drawings"/> holds no drawing function for the element's type.
    /// </summary>
    public Control Render(Element element) {
        Control drawn = Drawings[element.GetType()](element, Render);
        KeepInStep(element, () => {
            RoleTable.Show(element.Role, drawn, element.IsShown);
            drawn.IsEnabled = element.IsEnabled;
        });
        return drawn;
    }

    /// <summary>
    /// Runs <paramref name="show"/> now, and on the UI thread after each change of <paramref name="element"/>.
    /// </summary>
    private static void KeepInStep(Element element, Action show) {
        show();
        element.Changed += (_, _) => Dispatcher.UIThread.Invoke(show);
    }

    /// <summary>
    /// A frame with the look of the container's role around a grid that puts the children drawn by
    /// <paramref name="drawChild"/> in the container's direction, inside a scroll viewer when the container scrolls.
    /// A child that fills takes the free space of its column or row. Each child keeps the control it was drawn as while
    /// it stays in the container.
    /// </summary>
    private static Border DrawContainer(ContainerElement container, Func<Element, Control> drawChild) {
        double spacing = RoleTable.Spacing(container.Role, container.Direction);
        Grid grid = new() { ColumnSpacing = spacing, RowSpacing = spacing };
        Border frame = new() { Child = container.Scrolls ? Scrolling(grid, container.Direction) : grid };
        RoleTable.StyleContainer(container.Role, frame);
        DrawnChildren<Control> drawnChildren = new(drawChild);
        Action<Grid, Control, GridLength> place = Placements[container.Direction];
        KeepInStep(container, () => {
            grid.Children.Clear();
            grid.ColumnDefinitions.Clear();
            grid.RowDefinitions.Clear();
            container.Children.Zip(drawnChildren.Of(container.Children)).ToList().ForEach(pair => {
                grid.Children.Add(pair.Second);
                place(grid, pair.Second, pair.First.Fills ? GridLength.Star : GridLength.Auto);
            });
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
    /// A frame with the look of the text's role around the text, trimmed with an ellipsis where it does not fit.
    /// </summary>
    private static Border DrawText(TextElement element) {
        TextBlock text = new() { TextTrimming = TextTrimming.CharacterEllipsis };
        Border frame = new() { Child = text };
        RoleTable.StyleText(element.Role, frame, text);
        KeepInStep(element, () => text.Text = element.Text);
        return frame;
    }

    /// <summary>
    /// The symbol's character in the Fluent symbol font, with the look of the symbol's role.
    /// </summary>
    private static TextBlock DrawSymbol(SymbolElement element) {
        TextBlock symbol = new() { FontFamily = new(SymbolFontAddress) };
        RoleTable.StyleSymbol(element.Role, symbol);
        KeepInStep(element, () => symbol.Text = element.Character);
        return symbol;
    }

    /// <summary>
    /// The picture that the element names, from the resources, with the look of the picture's role.
    /// </summary>
    private static Image DrawPicture(PictureElement element) {
        Image picture = new();
        RenderOptions.SetBitmapInterpolationMode(picture, BitmapInterpolationMode.HighQuality);
        RoleTable.StylePicture(element.Role, picture);
        KeepInStep(element, () =>
            picture.Source = new Bitmap(AssetLoader.Open(new Uri(ResourceFolder + element.Name))));
        return picture;
    }
}