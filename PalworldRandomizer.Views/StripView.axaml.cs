using System.Runtime.CompilerServices;
using Avalonia;
using Avalonia.Collections;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Interactivity;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Views;

/// <summary>
/// The drawn tab strip of a <see cref="StripElement"/>. Its <see cref="StripPanel"/> puts a
/// <see cref="StripEntryView"/> for each entry of the element's strip at the strip's place, and the view puts the drawn
/// content of the entry into each. It draws the element's leading content at the left end and its trailing content at
/// the right end of the first row, hands the pointer's presses, moves, releases and double-clicks on the entries to the
/// strip with the entry under the pointer, captures the pointer while the strip drags a tab, and raises
/// <see cref="WindowSwitchRequestedEvent"/> when the strip asks for the window's switch.
/// </summary>
public partial class StripView : UserControl {
    /// <summary>
    /// The height of one row of the strip.
    /// </summary>
    public const double RowHeight = 36;

    /// <summary>
    /// Raised up the tree when the strip asks to switch the window between maximized and normal.
    /// </summary>
    public static readonly RoutedEvent<RoutedEventArgs> WindowSwitchRequestedEvent =
        RoutedEvent.Register<StripView, RoutedEventArgs>(nameof(ITabStrip.WindowSwitchRequested),
            RoutingStrategies.Bubble);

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
        ITabStrip strip = element.Strip;
        LeadingPresenter.Content = drawChild(element.Leading);
        TrailingPresenter.Content = drawChild(element.Trailing);
        EntriesPanel.Children.ForEachItem(view => ShowContent((StripEntryView)view, element, drawChild),
            static _ => { }, static () => { });
        EntriesPanel.Show(strip);
        strip.DragStarted += (_, _) => movingPointer!.Capture(EntriesPanel);
        strip.WindowSwitchRequested += (_, _) => RaiseEvent(new RoutedEventArgs(WindowSwitchRequestedEvent));
        EntriesPanel.PointerPressed += (_, pressed) =>
            Report(pressed, button => strip.Press(button, PointOf(pressed), EntryAt(pressed)));
        EntriesPanel.PointerMoved += (_, moved) => OnMoved(strip, moved);
        EntriesPanel.PointerReleased += (_, released) =>
            Report(released, button => strip.ReleaseButton(button, PointOf(released), EntryAt(released)));
        EntriesPanel.PointerCaptureLost += (_, _) => strip.LoseCapture();
        EntriesPanel.DoubleTapped += (_, tapped) => strip.DoubleClick(tapped.Source == EntriesPanel);
    }

    /// <summary>
    /// Puts the drawn content of the entry of <paramref name="view"/> into the view: the content that
    /// <paramref name="element"/> gives for the entry, drawn by <paramref name="drawChild"/> the first time.
    /// </summary>
    private void ShowContent(StripEntryView view, StripElement element, Func<Element, Control> drawChild) =>
        view.Content = contents.GetValue(view.Entry, entry => drawChild(element.ContentOf(entry)));

    /// <summary>
    /// Hands a move of the pointer to <paramref name="strip"/>, with the entry under the pointer and whether the left
    /// button is down, and keeps the pointer for a capture.
    /// </summary>
    private void OnMoved(ITabStrip strip, PointerEventArgs moved) {
        movingPointer = moved.Pointer;
        strip.Move(PointOf(moved), EntryAt(moved), moved.GetCurrentPoint(EntriesPanel).Properties.IsLeftButtonPressed);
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
}