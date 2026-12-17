using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shell;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Wpf;

/// <summary>
/// The drawn tab strip of an <see cref="ITabStrip"/>. It holds the drawn entries it is given, in the strip's order,
/// hands the strip the size each one needs, its width and the widths at the two ends of the first row, and puts each
/// drawn entry at the place that the strip gives its entry. It shows its leading content at the left end of the first
/// row, and its trailing content at the right end left of the <see cref="WindowControls"/>. The whole panel takes
/// input in the title area, so that it hands the strip each press, move and release of a mouse button that no button
/// inside the panel took, double-clicks on empty strip space included. It captures the pointer while the strip drags a
/// tab, and connects the window that holds it to the strip.
/// </summary>
internal sealed class StripView : Panel {
    /// <summary>
    /// The resource of the background of the entry under the pointer.
    /// </summary>
    private const string _hoveredEntryBackgroundKey = "SubtleFillColorSecondaryBrush";

    /// <summary>
    /// The resource of the background of the selected tab's entry, the window's background.
    /// </summary>
    private const string _selectedEntryBackgroundKey = "WindowBackground";

    /// <summary>
    /// The resource of the text color of the selected tab's entry.
    /// </summary>
    private const string _selectedEntryForegroundKey = "TextFillColorPrimaryBrush";

    /// <summary>
    /// The space between the frame of an entry and its content.
    /// </summary>
    private static readonly Thickness _entryPadding = new(12, 0, 12, 0);

    /// <summary>
    /// The style of an entry's frame: transparent, and lit while the pointer is over it.
    /// </summary>
    private static readonly Style _entryStyle = new(typeof(Border)) {
        Setters = { new Setter(Border.BackgroundProperty, Brushes.Transparent) },
        Triggers = {
            new Trigger {
                Property = IsMouseOverProperty,
                Value = true,
                Setters = {
                    new Setter(Border.BackgroundProperty, new DynamicResourceExtension(_hoveredEntryBackgroundKey)),
                },
            },
        },
    };

    /// <summary>
    /// The strip whose entries the panel shows and which takes the pointer's acts.
    /// </summary>
    private readonly ITabStrip _strip;

    /// <summary>
    /// The drawn content before the first tab.
    /// </summary>
    private readonly FrameworkElement _leading;

    /// <summary>
    /// The drawn content at the right end of the first row.
    /// </summary>
    private readonly FrameworkElement _trailing;

    /// <summary>
    /// The drawn entries in the panel, in the strip's order.
    /// </summary>
    private IReadOnlyList<FrameworkElement> _entries = [];

    /// <summary>
    /// Shows <paramref name="leading"/> and <paramref name="trailing"/> at the two ends of the first row of
    /// <paramref name="strip"/>, follows the strip's requests from now on, and connects the window that holds the
    /// panel to the strip once the panel is in it.
    /// </summary>
    public StripView(ITabStrip strip, FrameworkElement leading, FrameworkElement trailing) {
        _strip = strip;
        _leading = leading;
        _trailing = trailing;
        leading.VerticalAlignment = VerticalAlignment.Center;
        trailing.VerticalAlignment = VerticalAlignment.Center;
        InternalChildren.Add(leading);
        InternalChildren.Add(trailing);
        SetResourceReference(BackgroundProperty, RoleTable.ChromeBrush);
        WindowChrome.SetIsHitTestVisibleInChrome(this, true);
        strip.DragStarted += (_, _) => CaptureMouse();
        Loaded += (_, _) => strip.Connect((IMaximizableWindow)Window.GetWindow(this));
        MouseDown += OnPressed;
        MouseMove += OnMoved;
        MouseUp += OnReleased;
        LostMouseCapture += (_, _) => strip.LoseCapture();
    }

    /// <summary>
    /// A frame one row high, in the look of an entry, that shows <paramref name="content"/>.
    /// </summary>
    public static Border EntryFrame(FrameworkElement content) {
        content.VerticalAlignment = VerticalAlignment.Center;
        return new() {
            Height = MainWindow.TitleAreaHeight,
            Padding = _entryPadding,
            Style = _entryStyle,
            Child = content,
        };
    }

    /// <summary>
    /// Marks <paramref name="frame"/> as the selected tab's entry, with the window's background and the primary text
    /// color, when <paramref name="selected"/> is true, and else gives it the theme's dimmed text color and the
    /// background of its style.
    /// </summary>
    public static void MarkSelected(Border frame, bool selected) {
        if (selected) {
            frame.SetResourceReference(TextBlock.ForegroundProperty, _selectedEntryForegroundKey);
            frame.SetResourceReference(Border.BackgroundProperty, _selectedEntryBackgroundKey);
        } else {
            frame.SetResourceReference(TextBlock.ForegroundProperty, RoleTable.DimmedTextBrush);
            frame.ClearValue(Border.BackgroundProperty);
        }
    }

    /// <summary>
    /// Puts <paramref name="shownEntries"/> into the panel, in their order and in place of its entries before.
    /// </summary>
    public void ShowEntries(IReadOnlyList<FrameworkElement> shownEntries) {
        _entries.ToList().ForEach(InternalChildren.Remove);
        _entries = shownEntries;
        _entries.ToList().ForEach(entry => InternalChildren.Add(entry));
        InvalidateMeasure();
    }

    /// <summary>
    /// Measures the entries and both contents, hands the strip what it needs for the places of the entries, and asks
    /// for the given width and the height of the strip's rows.
    /// </summary>
    protected override Size MeasureOverride(Size availableSize) {
        Size childSpace = new(availableSize.Width, double.PositiveInfinity);
        InternalChildren.Cast<UIElement>().ToList().ForEach(child => child.Measure(childSpace));
        _strip.Measure(new(
            availableSize.Width,
            [.. _entries.Select(entry => new EntrySize(entry.DesiredSize.Width, entry.DesiredSize.Height))],
            0,
            WindowControls.TotalWidth,
            _leading.DesiredSize.Width,
            _trailing.DesiredSize.Width));
        return new(double.IsFinite(availableSize.Width) ? availableSize.Width : 0, _strip.Height);
    }

    /// <summary>
    /// Puts the leading content at the left end of the first row and the trailing content at the left side that the
    /// strip gives it, each over the row's height, and each entry at the place that the strip gives its entry.
    /// </summary>
    protected override Size ArrangeOverride(Size finalSize) {
        _leading.Arrange(new(0, 0, _leading.DesiredSize.Width, MainWindow.TitleAreaHeight));
        _trailing.Arrange(new(_strip.TrailingLeft, 0, _trailing.DesiredSize.Width, MainWindow.TitleAreaHeight));
        _entries.Zip(_strip.Places).ToList().ForEach(pair => pair.First.Arrange(RectOf(pair.Second)));
        return finalSize;
    }

    /// <summary>
    /// Hands a press of a mouse button to the strip with its point in the panel and its count in a row.
    /// </summary>
    private void OnPressed(object sender, MouseButtonEventArgs press) =>
        _strip.Press(PointerButtonNames.ByMouseButton[press.ChangedButton], PointOf(press), press.ClickCount);

    /// <summary>
    /// Hands a move of the pointer to the strip, with whether the left button is down.
    /// </summary>
    private void OnMoved(object sender, MouseEventArgs move) =>
        _strip.Move(PointOf(move), move.LeftButton == MouseButtonState.Pressed);

    /// <summary>
    /// Hands the release of a mouse button to the strip with its point in the panel, and then lets go of the pointer.
    /// </summary>
    private void OnReleased(object sender, MouseButtonEventArgs release) {
        _strip.Release(PointerButtonNames.ByMouseButton[release.ChangedButton], PointOf(release));
        ReleaseMouseCapture();
    }

    /// <summary>
    /// Where the pointer of <paramref name="pointer"/> is in the strip.
    /// </summary>
    private StripPoint PointOf(MouseEventArgs pointer) {
        Point point = pointer.GetPosition(this);
        return new(point.X, point.Y);
    }

    /// <summary>
    /// The rectangle of <paramref name="place"/> in the panel.
    /// </summary>
    private static Rect RectOf(EntryPlace place) => new(place.Left, place.Top, place.Width, place.Height);
}