using System.Runtime.CompilerServices;
using Avalonia;
using Avalonia.Collections;
using Avalonia.Controls;
using Avalonia.Input;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Avalonia;

/// <summary>
/// The drawn tab strip of a <see cref="StripElement"/>. Its <see cref="StripPanel"/> puts a
/// <see cref="StripEntryView"/> for each entry of the element's strip at the strip's place, and the view puts the drawn
/// content of the entry into each. The panel puts the element's leading content at the left end and its trailing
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
    /// The drawn content of each entry, drawn the first time its entry view is put into the panel and kept while the
    /// entry lives.
    /// </summary>
    private readonly ConditionalWeakTable<StripEntry, Control> contents = [];

    /// <summary>
    /// The strip of the shown element, once <see cref="Show"/> has handed it in.
    /// </summary>
    private ITabStrip? strip;

    /// <summary>
    /// The pointer of the last move on the entries, which the view captures when the strip starts a drag.
    /// </summary>
    private IPointer? movingPointer;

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
    /// Shows <paramref name="element"/> with the contents that <paramref name="drawChild"/> draws, and follows the
    /// changes and requests of its strip and hands it the pointer's acts from now on.
    /// </summary>
    public void Show(StripElement element, Func<Element, Control> drawChild) {
        ITabStrip shown = element.Strip;
        strip = shown;
        LeadingPresenter.Content = drawChild(element.Leading);
        TrailingPresenter.Content = drawChild(element.Trailing);
        EntriesPanel.Children.ForEachItem(child => ShowContent(child, element, drawChild),
            static _ => { }, static () => { });
        EntriesPanel.Show(shown, LeadingPresenter, TrailingPresenter);
        shown.DragStarted += (_, _) => movingPointer?.Capture(EntriesPanel);
        EntriesPanel.PointerPressed += (_, pressed) =>
            Report(pressed, button => shown.Press(button, PointOf(pressed), pressed.ClickCount));
        EntriesPanel.PointerMoved += (_, moved) => OnMoved(shown, moved);
        EntriesPanel.PointerReleased += (_, released) =>
            Report(released, button => shown.Release(button, PointOf(released)));
        EntriesPanel.PointerCaptureLost += (_, _) => shown.LoseCapture();
    }

    /// <summary>
    /// Connects the window that the view is now in to the strip, when it is a window that can be maximized, and keeps
    /// free the room for the window buttons that the window gives, when it gives one.
    /// </summary>
    protected override void OnAttachedToVisualTree(VisualTreeAttachmentEventArgs attachment) {
        base.OnAttachedToVisualTree(attachment);
        var topLevel = TopLevel.GetTopLevel(this);

        if (topLevel is IMaximizableWindow window) {
            strip?.Connect(window);
        }

        if (topLevel is IWindowButtonsHost host) {
            EntriesPanel.WindowButtonsRoom = host.WindowButtonsRoom;
        }
    }

    /// <summary>
    /// Puts the drawn content of the entry into <paramref name="child"/> when it is the view of an entry: the content
    /// that <paramref name="element"/> gives for the entry, drawn by <paramref name="drawChild"/> the first time.
    /// </summary>
    private void ShowContent(Control child, StripElement element, Func<Element, Control> drawChild) {
        if (child is StripEntryView view) {
            view.Content = contents.GetValue(view.Entry, entry => drawChild(element.ContentOf(entry)));
        }
    }

    /// <summary>
    /// Hands a move of the pointer to <paramref name="shown"/>, with whether the left button is down, and keeps the
    /// pointer for a capture.
    /// </summary>
    private void OnMoved(ITabStrip shown, PointerEventArgs moved) {
        movingPointer = moved.Pointer;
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