using System.IO;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Shell;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// Makes and sets the WPF objects that <see cref="TreeRenderer{TDrawn}"/> draws the window's tree with. The looks of
/// the roles are in <see cref="RoleTable"/> and <see cref="InputRoles"/>. A drawn button or text box takes input in
/// the title area.
/// </summary>
internal sealed class FrameworkDrawing : IFrameworkDrawing<FrameworkElement> {
    /// <summary>
    /// The folder beside the executable that holds the pictures that <see cref="PictureElement.Name"/> names.
    /// </summary>
    private const string _pictureFolder = "Resources";

    /// <summary>
    /// The resource of the background of an open pop-up list.
    /// </summary>
    private const string _popUpBackgroundKey = "FlyoutBackground";

    /// <summary>
    /// The resource of the border of an open pop-up list.
    /// </summary>
    private const string _popUpBorderKey = "FlyoutBorderBrush";

    /// <summary>
    /// The radius of the corners of an open pop-up list.
    /// </summary>
    private const double _popUpCornerRadius = 8;

    /// <summary>
    /// The space between the border of an open pop-up list and its rows.
    /// </summary>
    private const double _popUpPadding = 4;

    /// <inheritdoc/>
    public FrameworkElement MakeWindow(FrameworkElement content) => new MainWindow { Content = content };

    /// <inheritdoc/>
    public FrameworkElement MakeContainer(ElementRole role, ContainerDirection direction, bool scrolls) =>
        new ContainerFrame(role, direction, scrolls);

    /// <summary>
    /// Makes a frame with the look of <paramref name="role"/> around a text, which is trimmed with an ellipsis where
    /// it does not fit.
    /// </summary>
    public FrameworkElement MakeText(ElementRole role) {
        TextBlock text = new() { TextTrimming = TextTrimming.CharacterEllipsis };
        Border frame = new() { Child = text };
        RoleTable.StyleText(role, frame, text);
        return frame;
    }

    /// <summary>
    /// Makes a text in the Fluent symbol font with the look of <paramref name="role"/>.
    /// </summary>
    public FrameworkElement MakeSymbol(ElementRole role) {
        TextBlock symbol = new();
        symbol.SetResourceReference(TextBlock.FontFamilyProperty, MainWindow.SymbolFontKey);
        RoleTable.StyleSymbol(role, symbol);
        return symbol;
    }

    /// <inheritdoc/>
    public FrameworkElement MakePicture(ElementRole role) {
        Image picture = new();
        RenderOptions.SetBitmapScalingMode(picture, BitmapScalingMode.HighQuality);
        RoleTable.StylePicture(role, picture);
        return picture;
    }

    /// <inheritdoc/>
    public FrameworkElement MakeButton(ElementRole role, FrameworkElement content, bool activatesOnPress) {
        Button button = new() {
            Content = content,
            ClickMode = activatesOnPress ? ClickMode.Press : ClickMode.Release,
        };
        InputRoles.Apply(button, role);
        WindowChrome.SetIsHitTestVisibleInChrome(button, true);
        return button;
    }

    /// <summary>
    /// Makes a bordered box with rounded corners whose rows scroll when they do not fit. Every pop-up list has the
    /// same look, whatever <paramref name="role"/> it has.
    /// </summary>
    public FrameworkElement MakePopUpList(ElementRole role) {
        Border box = new() {
            BorderThickness = new(1),
            CornerRadius = new(_popUpCornerRadius),
            Padding = new(_popUpPadding),
            Child = new ScrollViewer {
                Content = new StackPanel(),
                VerticalScrollBarVisibility = ScrollBarVisibility.Auto,
            },
        };
        box.SetResourceReference(Border.BackgroundProperty, _popUpBackgroundKey);
        box.SetResourceReference(Border.BorderBrushProperty, _popUpBorderKey);
        return box;
    }

    /// <summary>
    /// Makes a flat button over the width of its list that shows <paramref name="content"/> at the left.
    /// </summary>
    public FrameworkElement MakeListRow(FrameworkElement content) {
        Button row = new() {
            Content = content,
            HorizontalAlignment = HorizontalAlignment.Stretch,
            HorizontalContentAlignment = HorizontalAlignment.Left,
        };
        InputRoles.Apply(row, ElementRole.FlatButton);
        return row;
    }

    /// <summary>
    /// Makes a pop-up window that holds <paramref name="list"/> under <paramref name="button"/>, with the edge that
    /// <paramref name="alignment"/> names at the same edge of the button, and closes on a click outside it. While the
    /// pop-up is open, the button is left out of hit testing, so that a press on the button only closes the pop-up, as
    /// a press anywhere else outside it does, and the button gets no click from it.
    /// </summary>
    public FrameworkElement MakePopUp(FrameworkElement button, FrameworkElement list, PopUpAlignment alignment,
        Action closed) {
        Popup popUp = new() {
            Child = list,
            PlacementTarget = button,
            Placement = PlacementMode.Custom,
            CustomPopupPlacementCallback = (popUpSize, buttonSize, _) => [
                new(new Point(LeftOffset(alignment, popUpSize, buttonSize), buttonSize.Height),
                    PopupPrimaryAxis.Horizontal),
            ],
            StaysOpen = false,
            AllowsTransparency = true,
        };
        popUp.Opened += (_, _) => button.IsHitTestVisible = false;
        popUp.Closed += (_, _) => {
            button.IsHitTestVisible = true;
            closed();
        };
        return popUp;
    }

    /// <summary>
    /// How far right of the left edge of a button of <paramref name="buttonSize"/> the left edge of a pop-up of
    /// <paramref name="popUpSize"/> goes, so that the edges that <paramref name="alignment"/> names line up.
    /// </summary>
    /// <exception cref="ArgumentOutOfRangeException">
    /// <paramref name="alignment"/> names no edge.
    /// </exception>
    private static double LeftOffset(PopUpAlignment alignment, Size popUpSize, Size buttonSize) => alignment switch {
        PopUpAlignment.Left => 0,
        PopUpAlignment.Right => buttonSize.Width - popUpSize.Width,
        _ => throw new ArgumentOutOfRangeException(nameof(alignment), alignment, null),
    };

    /// <inheritdoc/>
    public FrameworkElement MakeTextBox(ElementRole role) => new PlaceholderBox();

    /// <inheritdoc/>
    public FrameworkElement MakeStrip(ITabStrip strip, FrameworkElement leading, FrameworkElement trailing) =>
        new StripView(strip, leading, trailing);

    /// <summary>
    /// A drawn entry of a tab strip that shows <paramref name="content"/>. The entry takes no keyboard focus, so
    /// nothing runs <paramref name="choose"/>.
    /// </summary>
    public FrameworkElement MakeStripEntry(FrameworkElement content, Action choose) => StripView.EntryFrame(content);

    /// <inheritdoc/>
    public void SetTitle(FrameworkElement window, string title) => ((Window)window).Title = title;

    /// <inheritdoc/>
    public void SetChildren(FrameworkElement container, ContainerDirection direction,
        IReadOnlyList<(FrameworkElement Drawn, bool Fills)> children) =>
        ((ContainerFrame)container).Show(direction, children);

    /// <inheritdoc/>
    public void SetRows(FrameworkElement list, IReadOnlyList<FrameworkElement> rows) {
        var panel = (Panel)((ScrollViewer)((Border)list).Child).Content;
        panel.Children.Clear();
        rows.ToList().ForEach(row => panel.Children.Add(row));
    }

    /// <inheritdoc/>
    public void SetEntries(FrameworkElement strip, IReadOnlyList<FrameworkElement> entries) =>
        ((StripView)strip).ShowEntries(entries);

    /// <inheritdoc/>
    public void SetSelected(FrameworkElement entry, bool selected) => StripView.MarkSelected((Border)entry, selected);

    /// <inheritdoc/>
    public void SetText(FrameworkElement drawn, string text) => ((TextBlock)((Border)drawn).Child).Text = text;

    /// <inheritdoc/>
    public void SetCharacter(FrameworkElement drawn, string character) => ((TextBlock)drawn).Text = character;

    /// <summary>
    /// Sets the picture that <paramref name="drawn"/>, a drawn picture, shows to the file that <paramref name="name"/>
    /// names in <see cref="_pictureFolder"/>.
    /// </summary>
    public void SetPicture(FrameworkElement drawn, string name) => ((Image)drawn).Source =
        new BitmapImage(new Uri(Path.Combine(AppContext.BaseDirectory, _pictureFolder, name)));

    /// <inheritdoc/>
    public void SetBoxText(FrameworkElement drawn, string text) => ((PlaceholderBox)drawn).ShowText(text);

    /// <inheritdoc/>
    public void SetPlaceholder(FrameworkElement drawn, string placeholder) =>
        ((PlaceholderBox)drawn).ShowPlaceholder(placeholder);

    /// <inheritdoc/>
    public void SetAccessibleName(FrameworkElement drawn, string name) => AutomationProperties.SetName(drawn, name);

    /// <inheritdoc/>
    public void SetOpen(FrameworkElement popUp, bool open) => ((Popup)popUp).IsOpen = open;

    /// <inheritdoc/>
    public void SetShown(FrameworkElement drawn, ElementRole role, bool shown) =>
        drawn.Visibility = shown ? Visibility.Visible : RoleTable.HiddenVisibility(role);

    /// <inheritdoc/>
    public void SetEnabled(FrameworkElement drawn, bool enabled) => drawn.IsEnabled = enabled;

    /// <inheritdoc/>
    public void OnClick(FrameworkElement button, Action click) => ((ButtonBase)button).Click += (_, _) => click();

    /// <summary>
    /// Runs <paramref name="request"/> each time the right mouse button is released over <paramref name="button"/>.
    /// </summary>
    public void OnContextRequest(FrameworkElement button, Action request) =>
        button.MouseRightButtonUp += (_, _) => request();

    /// <inheritdoc/>
    public void OnEdit(FrameworkElement box, Action<string> edit) => ((PlaceholderBox)box).OnEdit(edit);

    /// <inheritdoc/>
    public void RunOnUIThread(FrameworkElement drawn, Action action) => drawn.Dispatcher.Invoke(action);

    /// <inheritdoc/>
    public void Focus(FrameworkElement drawn) => drawn.Focus();
}