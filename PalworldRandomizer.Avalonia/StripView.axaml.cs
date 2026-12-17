using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// The drawn tab strip of an <see cref="ITabStrip"/>. Its <see cref="StripEntriesPanel"/> holds the drawn entries it is
/// given, in the strip's order, at the strip's places, and puts the leading content at the left end and the trailing
/// content at the right end of the first row. The view hands the strip each press, move and release of a mouse button
/// on the panel that no button took, captures the pointer while the strip drags a tab, and when it is attached to a
/// window, connects that window to the strip when it can be maximized and keeps free the room that it gives for its
/// window buttons.
/// </summary>
public partial class StripView : UserControl {
    /// <summary>
    /// The height of one row of the strip.
    /// </summary>
    public const double RowHeight = 36;

    /// <summary>
    /// The shown strip, once <see cref="Show"/> has handed it in.
    /// </summary>
    private ITabStrip? _strip;

    /// <summary>
    /// The pointer of the last move on the entries, which the view captures when the strip starts a drag.
    /// </summary>
    private IPointer? _movingPointer;

    /// <summary>
    /// Loads the markup in <c>StripView.axaml</c>.
    /// </summary>
    public StripView() => InitializeComponent();

    /// <summary>
    /// The room kept free for the window buttons: its left and right sides at the two ends of the first row, outside
    /// the leading and the trailing content.
    /// </summary>
    public Thickness WindowButtonsRoom => EntriesPanel.WindowButtonsRoom;

    /// <summary>
    /// Shows <paramref name="shown"/> with <paramref name="leading"/> and <paramref name="trailing"/> at the two ends
    /// of its first row, and follows its requests and hands it the pointer's acts from now on.
    /// </summary>
    public void Show(ITabStrip shown, Control leading, Control trailing) {
        _strip = shown;
        LeadingPresenter.Content = leading;
        TrailingPresenter.Content = trailing;
        EntriesPanel.Show(shown, LeadingPresenter, TrailingPresenter);
        shown.DragStarted += (_, _) => _movingPointer?.Capture(EntriesPanel);
        EntriesPanel.PointerPressed += (_, pressed) =>
            Report(pressed, button => shown.Press(button, PointOf(pressed), pressed.ClickCount));
        EntriesPanel.PointerMoved += (_, moved) => OnMoved(shown, moved);
        EntriesPanel.PointerReleased += (_, released) =>
            Report(released, button => shown.Release(button, PointOf(released)));
        EntriesPanel.PointerCaptureLost += (_, _) => shown.LoseCapture();
    }

    /// <summary>
    /// Puts <paramref name="entries"/> into the entries' panel, in their order and in place of its entries before.
    /// </summary>
    public void ShowEntries(IReadOnlyList<Control> entries) => EntriesPanel.ShowEntries(entries);

    /// <summary>
    /// Connects the window that the view is now in to the strip, when it is a window that can be maximized, and keeps
    /// free the room for the window buttons that the window gives, when it gives one.
    /// </summary>
    protected override void OnAttachedToVisualTree(VisualTreeAttachmentEventArgs attachment) {
        base.OnAttachedToVisualTree(attachment);
        var topLevel = TopLevel.GetTopLevel(this);

        if (topLevel is IMaximizableWindow window) {
            _strip?.Connect(window);
        }

        if (topLevel is IWindowButtonsHost host) {
            EntriesPanel.WindowButtonsRoom = host.WindowButtonsRoom;
        }
    }

    /// <summary>
    /// Hands a move of the pointer to <paramref name="shown"/>, with whether the left button is down, and keeps the
    /// pointer for a capture.
    /// </summary>
    private void OnMoved(ITabStrip shown, PointerEventArgs moved) {
        _movingPointer = moved.Pointer;
        shown.Move(PointOf(moved), moved.GetCurrentPoint(EntriesPanel).Properties.IsLeftButtonPressed);
    }

    /// <summary>
    /// Runs <paramref name="report"/> with the strip's name of the button that <paramref name="pointerEvent"/> presses
    /// or releases, when the strip has a name for it.
    /// </summary>
    private void Report(PointerEventArgs pointerEvent, Action<PointerButton> report) {
        if (PointerButtonNames.ByUpdateKind.TryGetValue(
            pointerEvent.GetCurrentPoint(EntriesPanel).Properties.PointerUpdateKind, out PointerButton button)) {
            report(button);
        }
    }

    /// <summary>
    /// Where the pointer of <paramref name="pointerEvent"/> is in the strip.
    /// </summary>
    private StripPoint PointOf(PointerEventArgs pointerEvent) {
        Point position = pointerEvent.GetPosition(EntriesPanel);
        return new(position.X, position.Y);
    }
}