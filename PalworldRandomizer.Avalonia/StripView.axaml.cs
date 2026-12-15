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
/// content of the entry into each. It draws the element's leading content at the left end and its trailing content at
/// the right end of the first row, hands the strip each press, move and release of a mouse button on the entries'
/// panel that no button took, captures the pointer while the strip drags a tab, and connects the window that holds it
/// to the strip when that window can be maximized.
/// </summary>
public partial class StripView : UserControl {
    /// <summary>
    /// The height of one row of the strip.
    /// </summary>
    public const double RowHeight = 36;

    /// <summary>
    /// The strip's name of each pointer button, by Avalonia's kind of the press or release of that button.
    /// </summary>
    private static readonly IReadOnlyDictionary<PointerUpdateKind, PointerButton> PointerButtons =
        new Dictionary<PointerUpdateKind, PointerButton> {
            [PointerUpdateKind.LeftButtonPressed] = PointerButton.Left,
            [PointerUpdateKind.LeftButtonReleased] = PointerButton.Left,
            [PointerUpdateKind.MiddleButtonPressed] = PointerButton.Middle,
            [PointerUpdateKind.MiddleButtonReleased] = PointerButton.Middle,
            [PointerUpdateKind.RightButtonPressed] = PointerButton.Right,
            [PointerUpdateKind.RightButtonReleased] = PointerButton.Right,
            [PointerUpdateKind.XButton1Pressed] = PointerButton.Back,
            [PointerUpdateKind.XButton1Released] = PointerButton.Back,
            [PointerUpdateKind.XButton2Pressed] = PointerButton.Forward,
            [PointerUpdateKind.XButton2Released] = PointerButton.Forward,
        };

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
    /// Loads the markup in <c>StripView.axaml</c> and gives the entries' panel the widths of the first row's two ends
    /// whenever they change.
    /// </summary>
    public StripView() {
        InitializeComponent();
        LeadingPresenter.SizeChanged += (_, _) => EntriesPanel.LeadingWidth = LeadingPresenter.Bounds.Width;
        TrailingPresenter.SizeChanged += (_, _) => EntriesPanel.TrailingWidth = TrailingPresenter.Bounds.Width;
    }

    /// <summary>
    /// The room to keep free for the window buttons: its left and right sides at the two ends of the first row,
    /// outside the leading and the trailing content.
    /// </summary>
    public Thickness WindowButtonsRoom {
        get => EntriesPanel.WindowButtonsRoom;
        set {
            EntriesPanel.WindowButtonsRoom = value;
            Ends.Margin = value;
        }
    }

    /// <summary>
    /// Shows <paramref name="element"/> with the contents that <paramref name="drawChild"/> draws, and follows the
    /// changes and requests of its strip and hands it the pointer's acts from now on.
    /// </summary>
    public void Show(StripElement element, Func<Element, Control> drawChild) {
        ITabStrip shown = element.Strip;
        strip = shown;
        LeadingPresenter.Content = drawChild(element.Leading);
        TrailingPresenter.Content = drawChild(element.Trailing);
        EntriesPanel.Children.ForEachItem(view => ShowContent((StripEntryView)view, element, drawChild),
            static _ => { }, static () => { });
        EntriesPanel.Show(shown);
        shown.DragStarted += (_, _) => movingPointer?.Capture(EntriesPanel);
        EntriesPanel.PointerPressed += (_, pressed) =>
            Report(pressed, button => shown.Press(button, PointOf(pressed), pressed.ClickCount));
        EntriesPanel.PointerMoved += (_, moved) => OnMoved(shown, moved);
        EntriesPanel.PointerReleased += (_, released) =>
            Report(released, button => shown.Release(button, PointOf(released)));
        EntriesPanel.PointerCaptureLost += (_, _) => shown.LoseCapture();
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
    /// Puts the drawn content of the entry of <paramref name="view"/> into the view: the content that
    /// <paramref name="element"/> gives for the entry, drawn by <paramref name="drawChild"/> the first time.
    /// </summary>
    private void ShowContent(StripEntryView view, StripElement element, Func<Element, Control> drawChild) =>
        view.Content = contents.GetValue(view.Entry, entry => drawChild(element.ContentOf(entry)));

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
        if (PointerButtons.TryGetValue(pointerEvent.GetCurrentPoint(EntriesPanel).Properties.PointerUpdateKind,
            out PointerButton button)) {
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