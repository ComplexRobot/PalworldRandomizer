using Avalonia.Automation;
using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Input;
using Avalonia.Layout;
using Avalonia.Media;
using Avalonia.Media.Imaging;
using Avalonia.Platform;
using Avalonia.Threading;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// Draws the window's tree for <see cref="TreeRenderer{TDrawn}"/> with Avalonia controls, on desktop and in the
/// browser. The looks of the roles are in <see cref="RoleTable"/> and <see cref="InputRoles"/>.
/// </summary>
/// <param name="showWindow">
/// Puts the drawn content of the window into what the host shows as the window, and returns that: a
/// <see cref="Window"/> on desktop, or the content itself in the browser.
/// </param>
public sealed class FrameworkDrawing(Func<Control, Control> showWindow) : IFrameworkDrawing<Control> {
    /// <summary>
    /// The address of the resources of the assembly that holds this class.
    /// </summary>
    private static readonly string _resourceFolder =
        $"avares://{typeof(FrameworkDrawing).Assembly.GetName().Name}/Resources/";

    /// <summary>
    /// The address of the Fluent symbol font, in the folder <c>Fonts</c> of the resources.
    /// </summary>
    private static readonly string _symbolFontAddress = _resourceFolder + "Fonts#FluentSystemIcons-Regular";

    /// <summary>
    /// How a container puts a drawn child in its grid, by the container's direction, given the size of the child's
    /// column or row. Side by side, the child gets the next column and is centered from top to bottom; one under
    /// another, it gets the next row; as a layer, it takes the grid's one cell.
    /// </summary>
    private static readonly IReadOnlyDictionary<ContainerDirection, Action<Grid, Control, GridLength>> _placements =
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
    /// The placement under its button of a pop-up that lines up with each edge of the button.
    /// </summary>
    private static readonly IReadOnlyDictionary<PopUpAlignment, PlacementMode> _popUpPlacements =
        new Dictionary<PopUpAlignment, PlacementMode> {
            [PopUpAlignment.Left] = PlacementMode.BottomEdgeAlignedLeft,
            [PopUpAlignment.Right] = PlacementMode.BottomEdgeAlignedRight,
        };

    /// <summary>
    /// Puts <paramref name="content"/> into what the host shows as the window.
    /// </summary>
    public Control MakeWindow(Control content) => showWindow(content);

    /// <summary>
    /// A frame with the look of the container's role around a grid, inside a scroll viewer when the container
    /// scrolls.
    /// </summary>
    public Control MakeContainer(ElementRole role, ContainerDirection direction, bool scrolls) {
        ContainerFrame frame = new();
        frame.Grid.ColumnSpacing = frame.Grid.RowSpacing = RoleTable.Spacing(role, direction);
        frame.Child = scrolls ? Scrolling(frame.Grid, direction) : frame.Grid;
        RoleTable.StyleContainer(role, frame);
        return frame;
    }

    /// <summary>
    /// A frame with the look of the text's role around a text block, which trims the text with an ellipsis where it
    /// does not fit.
    /// </summary>
    public Control MakeText(ElementRole role) {
        TextBlock text = new() { TextTrimming = TextTrimming.CharacterEllipsis };
        Border frame = new() { Child = text };
        RoleTable.StyleText(role, frame, text);
        return frame;
    }

    /// <summary>
    /// A text block in the Fluent symbol font with the look of the symbol's role.
    /// </summary>
    public Control MakeSymbol(ElementRole role) {
        TextBlock symbol = new() { FontFamily = new(_symbolFontAddress) };
        RoleTable.StyleSymbol(role, symbol);
        return symbol;
    }

    /// <summary>
    /// An image that scales its picture smoothly, with the look of the picture's role.
    /// </summary>
    public Control MakePicture(ElementRole role) {
        Image picture = new();
        RenderOptions.SetBitmapInterpolationMode(picture, BitmapInterpolationMode.HighQuality);
        RoleTable.StylePicture(role, picture);
        return picture;
    }

    /// <summary>
    /// A button in the look of <paramref name="role"/> that shows <paramref name="content"/>, and that is clicked on
    /// the press when <paramref name="activatesOnPress"/> is true and on the release otherwise.
    /// </summary>
    public Control MakeButton(ElementRole role, Control content, bool activatesOnPress) {
        Button button = new() {
            Content = content,
            ClickMode = activatesOnPress ? ClickMode.Press : ClickMode.Release,
        };
        InputRoles.Apply(button, role);
        return button;
    }

    /// <summary>
    /// The theme's box of a flyout around a panel that puts the rows one under another. The box scrolls the rows when
    /// they do not fit.
    /// </summary>
    public Control MakePopUpList(ElementRole role) => new FlyoutPresenter { Content = new StackPanel() };

    /// <summary>
    /// A button in the look of a row of a pop-up list that shows <paramref name="content"/>.
    /// </summary>
    public Control MakeListRow(Control content) {
        Button row = new() { Content = content };
        InputRoles.ApplyListRow(row);
        return row;
    }

    /// <summary>
    /// A pop-up under <paramref name="button"/>, lined up with the edge of the button that <paramref name="alignment"/>
    /// names, that holds <paramref name="list"/> and closes on a click outside it.
    /// </summary>
    public Control MakePopUp(Control button, Control list, PopUpAlignment alignment, Action closed) {
        Popup popUp = new() {
            Child = list,
            PlacementTarget = button,
            Placement = _popUpPlacements[alignment],
            IsLightDismissEnabled = true,
        };
        popUp.Closed += (_, _) => closed();
        return popUp;
    }

    /// <summary>
    /// A text box.
    /// </summary>
    public Control MakeTextBox(ElementRole role) => new TextBox();

    /// <summary>
    /// The drawn tab strip of <paramref name="strip"/>, with <paramref name="leading"/> and <paramref name="trailing"/>
    /// at the two ends of its first row.
    /// </summary>
    public Control MakeStrip(ITabStrip strip, Control leading, Control trailing) {
        StripView drawn = new();
        drawn.Show(strip, leading, trailing);
        return drawn;
    }

    /// <summary>
    /// A drawn entry of a tab strip that shows <paramref name="content"/>. The entry takes no keyboard focus, so
    /// nothing runs <paramref name="choose"/>.
    /// </summary>
    public Control MakeStripEntry(Control content, Action choose) => new StripEntryView { Content = content };

    /// <summary>
    /// Sets the title of <paramref name="window"/> when it is a <see cref="Window"/>. The content that the browser
    /// shows as the window has no title.
    /// </summary>
    public void SetTitle(Control window, string title) {
        if (window is Window shown) {
            shown.Title = title;
        }
    }

    /// <summary>
    /// Empties the grid of <paramref name="container"/> and puts each of <paramref name="children"/> into it in
    /// <paramref name="direction"/>. A child that fills takes the free space of its column or row.
    /// </summary>
    public void SetChildren(Control container, ContainerDirection direction,
        IReadOnlyList<(Control Drawn, bool Fills)> children) {
        Grid grid = ((ContainerFrame)container).Grid;
        Action<Grid, Control, GridLength> place = _placements[direction];
        grid.Children.Clear();
        grid.ColumnDefinitions.Clear();
        grid.RowDefinitions.Clear();
        children.ToList().ForEach(child => {
            grid.Children.Add(child.Drawn);
            place(grid, child.Drawn, child.Fills ? GridLength.Star : GridLength.Auto);
        });
    }

    /// <summary>
    /// Puts <paramref name="rows"/> into the panel of <paramref name="list"/> in place of its rows before.
    /// </summary>
    public void SetRows(Control list, IReadOnlyList<Control> rows) {
        var panel = (StackPanel)((FlyoutPresenter)list).Content!;
        panel.Children.Clear();
        panel.Children.AddRange(rows);
    }

    /// <summary>
    /// Puts <paramref name="entries"/> into <paramref name="strip"/>, a drawn tab strip, in place of its entries
    /// before.
    /// </summary>
    public void SetEntries(Control strip, IReadOnlyList<Control> entries) => ((StripView)strip).ShowEntries(entries);

    /// <summary>
    /// Draws <paramref name="entry"/>, a drawn entry of a tab strip, as the selected tab's when
    /// <paramref name="selected"/> is true, and as any other entry otherwise.
    /// </summary>
    public void SetSelected(Control entry, bool selected) => ((StripEntryView)entry).IsSelected = selected;

    /// <summary>
    /// Sets the text of the text block in <paramref name="drawn"/>, a drawn text, to <paramref name="text"/>.
    /// </summary>
    public void SetText(Control drawn, string text) => ((TextBlock)((Border)drawn).Child!).Text = text;

    /// <summary>
    /// Sets the text of <paramref name="drawn"/>, a drawn symbol, to <paramref name="character"/>.
    /// </summary>
    public void SetCharacter(Control drawn, string character) => ((TextBlock)drawn).Text = character;

    /// <summary>
    /// Sets the source of <paramref name="drawn"/>, a drawn picture, to the picture of the resources that
    /// <paramref name="name"/> names.
    /// </summary>
    public void SetPicture(Control drawn, string name) =>
        ((Image)drawn).Source = new Bitmap(AssetLoader.Open(new Uri(_resourceFolder + name)));

    /// <summary>
    /// Sets the text in <paramref name="drawn"/>, a drawn text box, to <paramref name="text"/>.
    /// </summary>
    public void SetBoxText(Control drawn, string text) => ((TextBox)drawn).Text = text;

    /// <summary>
    /// Sets the text that <paramref name="drawn"/>, a drawn text box, shows while it is empty to
    /// <paramref name="placeholder"/>.
    /// </summary>
    public void SetPlaceholder(Control drawn, string placeholder) => ((TextBox)drawn).PlaceholderText = placeholder;

    /// <summary>
    /// Sets the name by which assistive technology calls <paramref name="drawn"/> to <paramref name="name"/>.
    /// </summary>
    public void SetAccessibleName(Control drawn, string name) => AutomationProperties.SetName(drawn, name);

    /// <summary>
    /// Opens <paramref name="popUp"/> when <paramref name="open"/> is true and closes it otherwise.
    /// </summary>
    public void SetOpen(Control popUp, bool open) => ((Popup)popUp).IsOpen = open;

    /// <summary>
    /// Shows or hides <paramref name="drawn"/> in the way of <paramref name="role"/>.
    /// </summary>
    public void SetShown(Control drawn, ElementRole role, bool shown) => RoleTable.Show(role, drawn, shown);

    /// <summary>
    /// Lets <paramref name="drawn"/> take input when <paramref name="enabled"/> is true and not otherwise.
    /// </summary>
    public void SetEnabled(Control drawn, bool enabled) => drawn.IsEnabled = enabled;

    /// <summary>
    /// Runs <paramref name="click"/> on each click of <paramref name="button"/>, a drawn button or row.
    /// </summary>
    public void OnClick(Control button, Action click) => ((Button)button).Click += (_, _) => click();

    /// <summary>
    /// Runs <paramref name="request"/> on each context request of <paramref name="button"/>, such as a right-click,
    /// and marks the request handled.
    /// </summary>
    public void OnContextRequest(Control button, Action request) =>
        button.ContextRequested += (_, requested) => {
            request();
            requested.Handled = true;
        };

    /// <summary>
    /// Runs <paramref name="edit"/> with the text of <paramref name="box"/>, a drawn text box, on each change of it.
    /// </summary>
    public void OnEdit(Control box, Action<string> edit) {
        var textBox = (TextBox)box;
        textBox.TextChanged += (_, _) => edit(textBox.Text ?? "");
    }

    /// <summary>
    /// Runs <paramref name="action"/> on Avalonia's UI thread and waits for it.
    /// </summary>
    public void RunOnUIThread(Control drawn, Action action) => Dispatcher.UIThread.Invoke(action);

    /// <summary>
    /// Moves the keyboard focus to <paramref name="drawn"/>, with the focus mark that a move by the keyboard shows.
    /// </summary>
    public void Focus(Control drawn) => drawn.Focus(NavigationMethod.Tab);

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
    /// The frame of a drawn container, around the grid that puts the container's children.
    /// </summary>
    private sealed class ContainerFrame : Border {
        /// <summary>
        /// The grid that puts the container's children.
        /// </summary>
        public Grid Grid { get; } = new();
    }
}