using System.Windows;
using System.Windows.Controls;
using System.Windows.Controls.Primitives;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Shell;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Windows;

/// <summary>
/// The drawn tab strip of a <see cref="StripElement"/>. It puts the drawn content of each entry of the element's
/// strip in a frame of its own, hands the strip the size each frame needs, its width and the widths at the two ends
/// of the first row, and puts each frame at the place that the strip gives it. It draws the element's leading content
/// at the left end of the first row, and its trailing content at the right end left of the caption buttons. It hands
/// the pointer's presses, moves and releases to the strip with the entry under the pointer, captures the pointer
/// while the strip drags a tab, and switches its window between maximized and normal when the strip asks for it.
/// </summary>
internal sealed class StripPanel : Panel {
    /// <summary>
    /// The width of the minimize, maximize and close buttons that Windows draws at the right end of the title area,
    /// 46 each.
    /// </summary>
    private const double CaptionButtonsWidth = 3 * 46;

    /// <summary>
    /// The resource of the strip's background.
    /// </summary>
    private const string BackgroundKey = "SolidBackgroundFillColorQuarternaryBrush";

    /// <summary>
    /// The resource of the background of the entry under the pointer.
    /// </summary>
    private const string HoveredEntryBackgroundKey = "SubtleFillColorSecondaryBrush";

    /// <summary>
    /// The resource of the background of the selected tab's entry, the window's background.
    /// </summary>
    private const string SelectedEntryBackgroundKey = "WindowBackground";

    /// <summary>
    /// The resource of the text color of an entry.
    /// </summary>
    private const string EntryForegroundKey = "TextFillColorSecondaryBrush";

    /// <summary>
    /// The resource of the text color of the selected tab's entry.
    /// </summary>
    private const string SelectedEntryForegroundKey = "TextFillColorPrimaryBrush";

    /// <summary>
    /// The space between the frame of an entry and its content.
    /// </summary>
    private static readonly Thickness EntryPadding = new(12, 0, 12, 0);

    /// <summary>
    /// The style of an entry's frame: transparent, and lit while the pointer is over it.
    /// </summary>
    private static readonly Style EntryStyle = new(typeof(Border)) {
        Setters = { new Setter(Border.BackgroundProperty, Brushes.Transparent) },
        Triggers = {
            new Trigger {
                Property = IsMouseOverProperty,
                Value = true,
                Setters = {
                    new Setter(Border.BackgroundProperty, new DynamicResourceExtension(HoveredEntryBackgroundKey)),
                },
            },
        },
    };

    /// <summary>
    /// The strip whose entries the panel shows and which takes the pointer's acts.
    /// </summary>
    private readonly ITabStrip strip;

    /// <summary>
    /// The drawn content before the first tab.
    /// </summary>
    private readonly FrameworkElement leading;

    /// <summary>
    /// The drawn content at the right end of the first row.
    /// </summary>
    private readonly FrameworkElement trailing;

    /// <summary>
    /// Draws the content of an entry.
    /// </summary>
    private readonly Func<StripEntry, FrameworkElement> drawContent;

    /// <summary>
    /// The frame of each entry shown.
    /// </summary>
    private readonly Dictionary<StripEntry, Border> entryFrames = [];

    /// <summary>
    /// Shows the strip of <paramref name="element"/> with the contents that <paramref name="drawChild"/> draws, and
    /// follows the strip's changes and requests from now on.
    /// </summary>
    public StripPanel(StripElement element, Func<Element, FrameworkElement> drawChild) {
        strip = element.Strip;
        leading = drawChild(element.Leading);
        trailing = drawChild(element.Trailing);
        drawContent = entry => drawChild(element.ContentOf(entry));
        leading.VerticalAlignment = VerticalAlignment.Center;
        trailing.VerticalAlignment = VerticalAlignment.Center;
        InternalChildren.Add(leading);
        InternalChildren.Add(trailing);
        SetResourceReference(BackgroundProperty, BackgroundKey);
        strip.Changed += (_, _) => Dispatcher.Invoke(ShowEntries);
        strip.DragStarted += (_, _) => CaptureMouse();
        strip.WindowSwitchRequested += (_, _) => SwitchWindow();
        PreviewMouseDown += OnPressed;
        PreviewMouseMove += OnMoved;
        PreviewMouseUp += OnReleased;
        LostMouseCapture += (_, _) => strip.LoseCapture();
        ShowEntries();
    }

    /// <summary>
    /// Measures the frames and both contents, hands the strip what it needs for the places of the entries, and asks
    /// for the given width and the height of the strip's rows.
    /// </summary>
    protected override Size MeasureOverride(Size availableSize) {
        Size childSpace = new(availableSize.Width, double.PositiveInfinity);
        InternalChildren.Cast<UIElement>().ToList().ForEach(child => child.Measure(childSpace));
        strip.Measure(new(
            availableSize.Width,
            [.. strip.Entries.Select(entry => entryFrames[entry].DesiredSize)
                .Select(size => new EntrySize(size.Width, size.Height))],
            0,
            CaptionButtonsWidth,
            leading.DesiredSize.Width,
            trailing.DesiredSize.Width));
        return new(double.IsFinite(availableSize.Width) ? availableSize.Width : 0, strip.Height);
    }

    /// <summary>
    /// Puts the leading content at the left end and the trailing content at the right end of the first row, each over
    /// the row's height, and each frame at the place that the strip gives its entry.
    /// </summary>
    protected override Size ArrangeOverride(Size finalSize) {
        double trailingWidth = trailing.DesiredSize.Width;
        leading.Arrange(new(0, 0, leading.DesiredSize.Width, MainWindow.TitleAreaHeight));
        trailing.Arrange(new(finalSize.Width - CaptionButtonsWidth - trailingWidth, 0, trailingWidth,
            MainWindow.TitleAreaHeight));
        strip.Places.Where(place => entryFrames.ContainsKey(place.Entry)).ToList()
            .ForEach(place => entryFrames[place.Entry].Arrange(RectOf(place)));
        return finalSize;
    }

    /// <summary>
    /// Puts a frame in the panel for each entry of the strip that has none, takes out the frames of the entries that
    /// left it, and marks the frame of the selected tab's entry.
    /// </summary>
    private void ShowEntries() {
        entryFrames.Keys.Except(strip.Entries).ToList().ForEach(RemoveFrame);
        strip.Entries.Where(entry => !entryFrames.ContainsKey(entry)).ToList().ForEach(AddFrame);
        entryFrames.ToList().ForEach(pair => MarkSelected(pair.Value, pair.Key.Tab == strip.SelectedTab));
        InvalidateMeasure();
    }

    /// <summary>
    /// Puts a frame one row high with the drawn content of <paramref name="entry"/> into the panel. The frame takes
    /// input in the title area.
    /// </summary>
    private void AddFrame(StripEntry entry) {
        FrameworkElement content = drawContent(entry);
        content.VerticalAlignment = VerticalAlignment.Center;
        Border frame = new() {
            Height = MainWindow.TitleAreaHeight,
            Padding = EntryPadding,
            Style = EntryStyle,
            Child = content,
        };
        WindowChrome.SetIsHitTestVisibleInChrome(frame, true);
        entryFrames[entry] = frame;
        InternalChildren.Add(frame);
    }

    /// <summary>
    /// Takes the frame of <paramref name="entry"/> out of the panel.
    /// </summary>
    private void RemoveFrame(StripEntry entry) {
        InternalChildren.Remove(entryFrames[entry]);
        entryFrames.Remove(entry);
    }

    /// <summary>
    /// Hands a press of the left button on a button in an entry to the strip as a press on the entry's close button,
    /// which no button then sees, and any other press as a press with the entry under the pointer. A second press of
    /// the left button in a row goes to the strip as a double-click, which hit empty strip space when it hit the panel
    /// itself.
    /// </summary>
    private void OnPressed(object sender, MouseButtonEventArgs press) {
        StripEntry? entry = EntryAt(press);

        if (press.ChangedButton == MouseButton.Left && entry != null && IsInButton(press.OriginalSource)) {
            strip.PressCloseButton(entry);
            press.Handled = true;
        } else if (PointerButtonNames.ByMouseButton.TryGetValue(press.ChangedButton, out PointerButton button)) {
            strip.Press(button, PointOf(press), entry);
        }

        if (press.ChangedButton == MouseButton.Left && press.ClickCount == 2) {
            strip.DoubleClick(press.OriginalSource == this);
        }
    }

    /// <summary>
    /// Hands a move of the pointer to the strip, with the entry under the pointer and whether the left button is down.
    /// </summary>
    private void OnMoved(object sender, MouseEventArgs move) =>
        strip.Move(PointOf(move), EntryAt(move), move.LeftButton == MouseButtonState.Pressed);

    /// <summary>
    /// Hands the release of a mouse button to the strip and, for the middle button over an entry, the middle click,
    /// and then lets go of the pointer.
    /// </summary>
    private void OnReleased(object sender, MouseButtonEventArgs release) {
        StripEntry? entry = EntryAt(release);

        if (release.ChangedButton == MouseButton.Middle && entry != null) {
            strip.MiddleClick(entry);
        }

        strip.Release(PointOf(release), entry);
        ReleaseMouseCapture();
    }

    /// <summary>
    /// Switches the window that holds the panel between maximized and normal.
    /// </summary>
    private void SwitchWindow() {
        if (Window.GetWindow(this) is { } window) {
            window.WindowState = window.WindowState == WindowState.Maximized
                ? WindowState.Normal
                : WindowState.Maximized;
        }
    }

    /// <summary>
    /// The entry whose place holds the pointer of <paramref name="pointer"/>, or null when none does.
    /// </summary>
    private StripEntry? EntryAt(MouseEventArgs pointer) {
        Point point = pointer.GetPosition(this);
        return strip.Places.Where(place => RectOf(place).Contains(point)).Select(place => place.Entry).FirstOrDefault();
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

    /// <summary>
    /// Marks <paramref name="frame"/> as the selected tab's entry, with the window's background and the primary text
    /// color, when <paramref name="selected"/> is true, and else gives it the text color of an entry and the
    /// background of its style.
    /// </summary>
    private static void MarkSelected(Border frame, bool selected) {
        frame.SetResourceReference(TextBlock.ForegroundProperty,
            selected ? SelectedEntryForegroundKey : EntryForegroundKey);

        if (selected) {
            frame.SetResourceReference(Border.BackgroundProperty, SelectedEntryBackgroundKey);
        } else {
            frame.ClearValue(Border.BackgroundProperty);
        }
    }

    /// <summary>
    /// Whether <paramref name="source"/> is a button or lies in one.
    /// </summary>
    private static bool IsInButton(object source) => source is ButtonBase
        || (source is Visual visual && VisualTreeHelper.GetParent(visual) is { } parent && IsInButton(parent));
}