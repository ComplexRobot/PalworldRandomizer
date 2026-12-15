using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Interactivity;
using Avalonia.VisualTree;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Views;

/// <summary>
/// The tab strip of an <see cref="IShellViewModel"/>. Its <see cref="StripPanel"/> draws the entries of the shell's
/// <see cref="ITabStrip"/> at the strip's places, and the view hands the pointer's acts on the entries to the strip
/// with the entry under the pointer, captures the pointer when a drag starts, and raises
/// <see cref="WindowSwitchRequestedEvent"/> when the strip asks for the window's switch.
/// </summary>
public partial class TabStripView : UserControl {
    /// <summary>
    /// The height of one row of the strip, which the desktop window's title bar matches.
    /// </summary>
    public const double RowHeight = 36;

    /// <summary>
    /// Defines the <see cref="LeadingContent"/> property.
    /// </summary>
    public static readonly StyledProperty<object?> LeadingContentProperty =
        AvaloniaProperty.Register<TabStripView, object?>(nameof(LeadingContent));

    /// <summary>
    /// Defines the <see cref="TrailingContent"/> property.
    /// </summary>
    public static readonly StyledProperty<object?> TrailingContentProperty =
        AvaloniaProperty.Register<TabStripView, object?>(nameof(TrailingContent));

    /// <summary>
    /// Defines the <see cref="WindowButtonsRoom"/> property.
    /// </summary>
    public static readonly StyledProperty<Thickness> WindowButtonsRoomProperty =
        AvaloniaProperty.Register<TabStripView, Thickness>(nameof(WindowButtonsRoom));

    /// <summary>
    /// Raised up the tree when the strip asks to switch the window between maximized and normal. The desktop window
    /// handles it, and in the browser nothing does.
    /// </summary>
    public static readonly RoutedEvent<RoutedEventArgs> WindowSwitchRequestedEvent =
        RoutedEvent.Register<TabStripView, RoutedEventArgs>(
            nameof(ITabStrip.WindowSwitchRequested), RoutingStrategies.Bubble);

    /// <summary>
    /// The strip of the shell that is the data context.
    /// </summary>
    private ITabStrip? strip;

    /// <summary>
    /// The pointer of the last move handed to the strip, which the view captures when the strip starts a drag.
    /// </summary>
    private IPointer? movingPointer;

    /// <summary>
    /// Loads the markup in <c>TabStripView.axaml</c> and gives the entries' panel the widths of the first row's two
    /// ends whenever they change.
    /// </summary>
    public TabStripView() {
        InitializeComponent();
        LeadingPresenter.SizeChanged += (_, _) => EntriesPanel.LeadingWidth = LeadingPresenter.Bounds.Width;
        TrailingPresenter.SizeChanged += (_, _) => EntriesPanel.TrailingWidth = TrailingPresenter.Bounds.Width;
    }

    /// <summary>
    /// The content before the first tab, in the first row.
    /// </summary>
    public object? LeadingContent {
        get => GetValue(LeadingContentProperty);
        set => SetValue(LeadingContentProperty, value);
    }

    /// <summary>
    /// The content at the right end of the first row.
    /// </summary>
    public object? TrailingContent {
        get => GetValue(TrailingContentProperty);
        set => SetValue(TrailingContentProperty, value);
    }

    /// <summary>
    /// The room to keep free for the window buttons: its left and right sides at the two ends of the first row,
    /// outside the content before the first tab and the content at the right end.
    /// </summary>
    public Thickness WindowButtonsRoom {
        get => GetValue(WindowButtonsRoomProperty);
        set => SetValue(WindowButtonsRoomProperty, value);
    }

    /// <summary>
    /// Follows the strip of the shell that becomes the data context.
    /// </summary>
    protected override void OnDataContextChanged(EventArgs change) {
        base.OnDataContextChanged(change);

        if (strip == null && DataContext is IShellViewModel shell) {
            Follow(shell.TabStrip);
        }
    }

    /// <summary>
    /// Gives the entries' panel the room for the window buttons when the room changes.
    /// </summary>
    protected override void OnPropertyChanged(AvaloniaPropertyChangedEventArgs change) {
        base.OnPropertyChanged(change);

        if (change.Property == WindowButtonsRoomProperty) {
            EntriesPanel.WindowButtonsRoom = WindowButtonsRoom;
        }
    }

    /// <summary>
    /// Shows the entries of <paramref name="followed"/> and hands it the pointer's acts on the strip from now on.
    /// </summary>
    private void Follow(ITabStrip followed) {
        strip = followed;
        EntriesPanel.Show(followed);
        followed.DragStarted += (_, _) => movingPointer?.Capture(EntriesPanel);
        followed.WindowSwitchRequested += (_, _) => RaiseEvent(new RoutedEventArgs(WindowSwitchRequestedEvent));
        EntriesPanel.AddHandler(PointerPressedEvent, OnPressed, RoutingStrategies.Tunnel);
        EntriesPanel.AddHandler(PointerMovedEvent, OnMoved, RoutingStrategies.Tunnel);
        EntriesPanel.AddHandler(PointerReleasedEvent, OnReleased, RoutingStrategies.Tunnel);
        EntriesPanel.PointerCaptureLost += (_, _) => followed.LoseCapture();
        AddHandler(DoubleTappedEvent, OnDoubleTapped);
    }

    /// <summary>
    /// Hands a press of the left button on a tab's close button to the strip as such, and any other press of a mouse
    /// button as a press with the entry under the pointer.
    /// </summary>
    private void OnPressed(object? sender, PointerPressedEventArgs pressed) {
        StripEntry? entry = EntryAt(pressed);
        PointerButton? button = ButtonOf(pressed.GetCurrentPoint(EntriesPanel).Properties.PointerUpdateKind);

        if (button == PointerButton.Left && entry != null && IsInButton(pressed.Source)) {
            strip!.PressCloseButton(entry);
        } else if (button is { } pressedButton) {
            strip!.Press(pressedButton, PointOf(pressed), entry);
        }
    }

    /// <summary>
    /// Hands a move of the pointer to the strip, with the entry under the pointer and whether the left button is down.
    /// </summary>
    private void OnMoved(object? sender, PointerEventArgs moved) {
        movingPointer = moved.Pointer;
        bool leftButtonDown = moved.GetCurrentPoint(EntriesPanel).Properties.IsLeftButtonPressed;
        strip!.Move(PointOf(moved), EntryAt(moved), leftButtonDown);
    }

    /// <summary>
    /// Hands the release of a mouse button to the strip, and, for the middle button over an entry, the middle click.
    /// </summary>
    private void OnReleased(object? sender, PointerReleasedEventArgs released) {
        StripEntry? entry = EntryAt(released);

        if (released.InitialPressMouseButton == MouseButton.Middle && entry != null) {
            strip!.MiddleClick(entry);
        }

        strip!.Release(PointOf(released), entry);
    }

    /// <summary>
    /// Hands a double-click in the strip to the strip, with whether it hit empty strip space.
    /// </summary>
    private void OnDoubleTapped(object? sender, TappedEventArgs tapped) =>
        strip!.DoubleClick(tapped.Source is Visual source && IsEmptySpace(source));

    /// <summary>
    /// The entry under the pointer of <paramref name="pointerEvent"/>, or null when none is.
    /// </summary>
    private StripEntry? EntryAt(PointerEventArgs pointerEvent) =>
        EntriesPanel.EntryAt(pointerEvent.GetPosition(EntriesPanel));

    /// <summary>
    /// Where the pointer of <paramref name="pointerEvent"/> is in the strip.
    /// </summary>
    private StripPoint PointOf(PointerEventArgs pointerEvent) {
        Point position = pointerEvent.GetPosition(EntriesPanel);
        return new(position.X, position.Y);
    }

    /// <summary>
    /// The strip's name of the mouse button that <paramref name="kind"/> presses, or null for any other change.
    /// </summary>
    private static PointerButton? ButtonOf(PointerUpdateKind kind) => kind switch {
        PointerUpdateKind.LeftButtonPressed => PointerButton.Left,
        PointerUpdateKind.MiddleButtonPressed => PointerButton.Middle,
        PointerUpdateKind.RightButtonPressed => PointerButton.Right,
        PointerUpdateKind.XButton1Pressed => PointerButton.Back,
        PointerUpdateKind.XButton2Pressed => PointerButton.Forward,
        _ => null,
    };

    /// <summary>
    /// Whether <paramref name="source"/> lies in a button.
    /// </summary>
    private static bool IsInButton(object? source) =>
        source is Visual visual && visual.GetSelfAndVisualAncestors().OfType<Button>().Any();

    /// <summary>
    /// Whether <paramref name="source"/> is empty strip space: in no entry, no button and neither the content before
    /// the first tab nor the content at the right end.
    /// </summary>
    private bool IsEmptySpace(Visual source) => !source.GetSelfAndVisualAncestors().Any(visual =>
        visual is StripEntryView or Button || visual == LeadingPresenter || visual == TrailingPresenter);
}