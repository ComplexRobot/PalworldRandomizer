using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Shell;
using System.Windows.Threading;
using PalworldRandomizer.Presentation.Elements;

namespace PalworldRandomizer.Windows;

/// <summary>
/// The drawing functions of the elements that take input: the button with its pop-up list, the pop-up list, the text
/// box and the tab strip. Each takes the element and a function that draws a child element, and keeps the values of
/// its own kind in step with the element on the UI thread. A drawn button or text box takes input in the title area.
/// </summary>
internal static class InputRenderers {
    /// <summary>
    /// The resource of the background of an open pop-up list.
    /// </summary>
    private const string PopUpBackgroundKey = "FlyoutBackground";

    /// <summary>
    /// The resource of the border of an open pop-up list.
    /// </summary>
    private const string PopUpBorderKey = "FlyoutBorderBrush";

    /// <summary>
    /// The resource of the color of a text box's placeholder.
    /// </summary>
    private const string PlaceholderForegroundKey = "TextFillColorSecondaryBrush";

    /// <summary>
    /// The radius of the corners of an open pop-up list.
    /// </summary>
    private const double PopUpCornerRadius = 8;

    /// <summary>
    /// The space between the border of an open pop-up list and its items.
    /// </summary>
    private const double PopUpPadding = 4;

    /// <summary>
    /// The space at the left of a text box's placeholder, where the text box starts its text.
    /// </summary>
    private static readonly Thickness PlaceholderMargin = new(11, 0, 0, 0);

    /// <summary>
    /// Puts the drawing function of each kind of element that takes input into <paramref name="table"/>, which holds a
    /// function by type of element that draws an element of that type with the function that draws a child element.
    /// </summary>
    public static void Register(
        IDictionary<Type, Func<Element, Func<Element, FrameworkElement>, FrameworkElement>> table) {
        Add<ButtonElement>(table, DrawButton);
        Add<PopUpListElement>(table, DrawPopUpList);
        Add<TextBoxElement>(table, (box, _) => DrawTextBox(box));
        Add<StripElement>(table, (strip, drawChild) => new StripPanel(strip, drawChild));
    }

    /// <summary>
    /// Puts <paramref name="draw"/> into <paramref name="table"/> as the drawing function of the elements of the type
    /// <typeparamref name="TElement"/>.
    /// </summary>
    private static void Add<TElement>(
        IDictionary<Type, Func<Element, Func<Element, FrameworkElement>, FrameworkElement>> table,
        Func<TElement, Func<Element, FrameworkElement>, FrameworkElement> draw) where TElement : Element =>
        table[typeof(TElement)] = (element, drawChild) => draw((TElement)element, drawChild);

    /// <summary>
    /// A button in the look of the button's role that shows the drawn content, activates the button on a click, or on
    /// the press when the button activates on press, and asks for its context on a right-click. A button with a pop-up
    /// list comes with the list, which opens under it while the list is shown.
    /// </summary>
    private static FrameworkElement DrawButton(ButtonElement button, Func<Element, FrameworkElement> drawChild) {
        Button drawn = new() {
            Content = drawChild(button.Content),
            ClickMode = button.ActivatesOnPress ? ClickMode.Press : ClickMode.Release,
        };
        InputRoles.Apply(drawn, button.Role);
        WindowChrome.SetIsHitTestVisibleInChrome(drawn, true);
        drawn.Click += (_, _) => button.Activate();
        drawn.MouseRightButtonUp += (_, _) => button.RequestContext();
        return button.PopUp is { } popUp ? WithPopUp(drawn, popUp, drawChild(popUp)) : drawn;
    }

    /// <summary>
    /// A grid with <paramref name="drawn"/> and a pop-up window under it that holds <paramref name="list"/>, the drawn
    /// <paramref name="popUp"/>. The window is open while the list is shown, and the list stops being shown when the
    /// window closes for another reason, such as a click outside it.
    /// </summary>
    private static Grid WithPopUp(Button drawn, PopUpListElement popUp, FrameworkElement list) {
        Popup host = new() {
            Child = list,
            PlacementTarget = drawn,
            Placement = PlacementMode.Bottom,
            StaysOpen = false,
            AllowsTransparency = true,
            IsOpen = popUp.IsShown,
        };
        host.Closed += (_, _) => popUp.IsShown = false;
        Follow(popUp, host, () => host.IsOpen = popUp.IsShown);
        return new() { Children = { drawn, host } };
    }

    /// <summary>
    /// A bordered box with rounded corners that holds a flat button for each drawn item of the list, one under
    /// another, which picks that item on a click. The items scroll when they do not fit, and the box draws them again
    /// when the list's items change.
    /// </summary>
    private static Border DrawPopUpList(PopUpListElement list, Func<Element, FrameworkElement> drawChild) {
        StackPanel rows = new();
        IReadOnlyList<Element>? shownItems = null;
        Border drawn = new() {
            BorderThickness = new(1),
            CornerRadius = new(PopUpCornerRadius),
            Padding = new(PopUpPadding),
            Child = new ScrollViewer { Content = rows, VerticalScrollBarVisibility = ScrollBarVisibility.Auto },
        };
        drawn.SetResourceReference(Border.BackgroundProperty, PopUpBackgroundKey);
        drawn.SetResourceReference(Border.BorderBrushProperty, PopUpBorderKey);

        void ShowItems() {
            if (shownItems == list.Items) {
                return;
            }

            shownItems = list.Items;
            rows.Children.Clear();
            list.Items.Select((item, index) => ItemButton(list, drawChild(item), index)).ToList()
                .ForEach(row => rows.Children.Add(row));
        }

        ShowItems();
        Follow(list, drawn, ShowItems);
        return drawn;
    }

    /// <summary>
    /// A flat button over the width of its list that shows <paramref name="content"/> at the left and picks the item
    /// at <paramref name="index"/> of <paramref name="list"/> on a click.
    /// </summary>
    private static Button ItemButton(PopUpListElement list, FrameworkElement content, int index) {
        Button row = new() { Content = content };
        InputRoles.Apply(row, ElementRole.FlatButton);
        row.HorizontalContentAlignment = HorizontalAlignment.Left;
        row.Click += (_, _) => list.Pick(index);
        return row;
    }

    /// <summary>
    /// A text box that shows the box's text and hands each edit to the box, with the box's placeholder over it while
    /// the text is empty.
    /// </summary>
    private static Grid DrawTextBox(TextBoxElement box) {
        TextBox input = new() { Text = box.Text };
        TextBlock placeholder = new() {
            IsHitTestVisible = false,
            VerticalAlignment = VerticalAlignment.Center,
            Margin = PlaceholderMargin,
        };
        placeholder.SetResourceReference(TextBlock.ForegroundProperty, PlaceholderForegroundKey);
        ShowText(box, input, placeholder);
        input.TextChanged += (_, _) => box.Edit(input.Text);
        Follow(box, input, () => ShowText(box, input, placeholder));
        Grid drawn = new() { Children = { input, placeholder } };
        WindowChrome.SetIsHitTestVisibleInChrome(drawn, true);
        return drawn;
    }

    /// <summary>
    /// Puts the text of <paramref name="box"/> into <paramref name="input"/> when it differs, and its placeholder into
    /// <paramref name="placeholder"/>, which shows only while the text is empty.
    /// </summary>
    private static void ShowText(TextBoxElement box, TextBox input, TextBlock placeholder) {
        if (input.Text != box.Text) {
            input.Text = box.Text;
        }

        placeholder.Text = box.Placeholder;
        placeholder.Visibility = box.Text.Length == 0 ? Visibility.Visible : Visibility.Collapsed;
    }

    /// <summary>
    /// Runs <paramref name="update"/> on the UI thread of <paramref name="drawn"/> each time
    /// <paramref name="element"/> changes.
    /// </summary>
    private static void Follow(Element element, DispatcherObject drawn, Action update) =>
        element.Changed += (_, _) => drawn.Dispatcher.Invoke(update);
}