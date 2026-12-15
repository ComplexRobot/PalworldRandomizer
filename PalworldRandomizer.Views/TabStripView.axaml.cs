using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Views;

/// <summary>
/// The tab strip of an <see cref="IShellViewModel"/>. Its <see cref="StripPanel"/> draws the entries of the shell's
/// <see cref="ITabStrip"/> at the strip's places, and the view hands the strip each press, move and release of a mouse
/// button on the entries' panel that no button took, captures the pointer when a drag starts, and connects the window
/// that holds it to the strip when that window can be maximized.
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
    /// Connects the window that the view is now in to the strip, when it is a window that can be maximized.
    /// </summary>
    protected override void OnAttachedToVisualTree(VisualTreeAttachmentEventArgs attachment) {
        base.OnAttachedToVisualTree(attachment);

        if (TopLevel.GetTopLevel(this) is IMaximizableWindow window) {
            strip?.Connect(window);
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
        EntriesPanel.PointerPressed += OnPressed;
        EntriesPanel.PointerMoved += OnMoved;
        EntriesPanel.PointerReleased += OnReleased;
        EntriesPanel.PointerCaptureLost += (_, _) => followed.LoseCapture();
    }

    /// <summary>
    /// Hands a press of a mouse button to the strip with its point in the panel and its count in a row.
    /// </summary>
    private void OnPressed(object? sender, PointerPressedEventArgs pressed) {
        if (ButtonOf(pressed) is { } button) {
            strip!.Press(button, PointOf(pressed), pressed.ClickCount);
        }
    }

    /// <summary>
    /// Hands a move of the pointer to the strip, with whether the left button is down.
    /// </summary>
    private void OnMoved(object? sender, PointerEventArgs moved) {
        movingPointer = moved.Pointer;
        bool leftButtonDown = moved.GetCurrentPoint(EntriesPanel).Properties.IsLeftButtonPressed;
        strip!.Move(PointOf(moved), leftButtonDown);
    }

    /// <summary>
    /// Hands the release of a mouse button to the strip with its point in the panel.
    /// </summary>
    private void OnReleased(object? sender, PointerReleasedEventArgs released) {
        if (ButtonOf(released) is { } button) {
            strip!.Release(button, PointOf(released));
        }
    }

    /// <summary>
    /// Where the pointer of <paramref name="pointerEvent"/> is in the strip.
    /// </summary>
    private StripPoint PointOf(PointerEventArgs pointerEvent) {
        Point position = pointerEvent.GetPosition(EntriesPanel);
        return new(position.X, position.Y);
    }

    /// <summary>
    /// The strip's name of the mouse button that <paramref name="pointerEvent"/> presses or releases, or null for any
    /// other change.
    /// </summary>
    private PointerButton? ButtonOf(PointerEventArgs pointerEvent) =>
        pointerEvent.GetCurrentPoint(EntriesPanel).Properties.PointerUpdateKind switch {
            PointerUpdateKind.LeftButtonPressed or PointerUpdateKind.LeftButtonReleased => PointerButton.Left,
            PointerUpdateKind.MiddleButtonPressed or PointerUpdateKind.MiddleButtonReleased => PointerButton.Middle,
            PointerUpdateKind.RightButtonPressed or PointerUpdateKind.RightButtonReleased => PointerButton.Right,
            PointerUpdateKind.XButton1Pressed or PointerUpdateKind.XButton1Released => PointerButton.Back,
            PointerUpdateKind.XButton2Pressed or PointerUpdateKind.XButton2Released => PointerButton.Forward,
            _ => null,
        };
}