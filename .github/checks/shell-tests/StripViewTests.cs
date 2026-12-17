using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Presenters;
using Avalonia.Controls.Primitives;
using Avalonia.Headless;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using Avalonia.Interactivity;
using Avalonia.Threading;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Avalonia;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Headless tests of the drawn tab strip in the drawn window's tree of a test shell.
/// </summary>
public sealed class StripViewTests {
    /// <summary>
    /// The width of a test window that holds about four tabs in a row.
    /// </summary>
    private const double _narrowWidth = 640;

    /// <summary>
    /// The width of a test window that holds many tabs in a row.
    /// </summary>
    private const double _wideWidth = 1200;

    /// <summary>
    /// The width of a desktop test window whose first row has no room for a tab beside the content at its two ends.
    /// </summary>
    private const double _noTabInTheFirstRowWidth = 360;

    /// <summary>
    /// The width of a desktop test window whose first row holds one tab at most beside the content at its two ends,
    /// while a whole row holds more.
    /// </summary>
    private const double _fewTabsInTheFirstRowWidth = 460;

    /// <summary>
    /// How far the drag tests move the pointer within the pressed tab, which is far enough to start a drag.
    /// </summary>
    private const double _pastTheDragThreshold = 10;

    /// <summary>
    /// The height of the test windows.
    /// </summary>
    private const double _windowHeight = 600;

    /// <summary>
    /// How many tabs the tests that wrap the strip add to the one the shell starts with.
    /// </summary>
    private const int _addedTabs = 9;

    /// <summary>
    /// How long an Undo item stays in the strip.
    /// </summary>
    private static readonly TimeSpan _undoItemLifetime = TimeSpan.FromSeconds(30);

    /// <summary>
    /// The strip draws the shell's entries in the shell's order, row by row, with the plus last.
    /// </summary>
    [AvaloniaTest]
    public void EntriesAreDrawnInTheShellsOrder() {
        ShownWindow shown = ShowWithTabs(_narrowWidth);
        shown.Shell.CloseTabCommand.Execute((ITabViewModel)shown.Shell.Entries[2]);
        shown.Settle();
        Assert.That(shown.Entries.Select(shown.EntryOf).SkipLast(1), Is.EqualTo(shown.Shell.Entries));
        Assert.That(shown.Entries[^1], Is.SameAs(shown.Plus));
    }

    /// <summary>
    /// An entry keeps its drawn view while it stays in the strip: a move of a tab, a new tab and a click that selects
    /// another tab leave the views of the entries as they were.
    /// </summary>
    [AvaloniaTest]
    public void EntriesKeepTheirViewsWhileTheyStay() {
        ShownWindow shown = ShowWithTabs(_wideWidth);
        List<object> entries = [.. shown.Shell.Entries];
        List<StripEntryView> views = [.. entries.Select(shown.EntryFor)];
        shown.Shell.MoveTab((ITabViewModel)entries[^1], 0);
        shown.Shell.NewTabCommand.Execute(null);
        shown.Settle();
        shown.Click(shown.EntryFor(entries[0]));
        Assert.That(entries.Select(shown.EntryFor), Is.EqualTo(views));
    }

    /// <summary>
    /// A click on the plus adds a tab after the last entry and selects it.
    /// </summary>
    [AvaloniaTest]
    public void PlusAddsATab() {
        ShownWindow shown = Show(_wideWidth);
        shown.Click(shown.Plus);
        Assert.That(shown.Shell.Entries, Has.Count.EqualTo(2));
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(shown.Shell.Entries[^1]));
        Assert.That(shown.EntryFor(shown.Shell.SelectedTab).IsSelected, Is.True);
    }

    /// <summary>
    /// A click on a tab selects it in the shell, and the strip marks it as the only selected one.
    /// </summary>
    [AvaloniaTest]
    public void ClickSelectsATab() {
        ShownWindow shown = ShowWithTabs(_wideWidth);
        var first = (ITabViewModel)shown.Shell.Entries[0];
        shown.Click(shown.EntryFor(first));
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(first));
        Assert.That(shown.Entries.Where(entry => entry.IsSelected).Select(shown.EntryOf),
            Is.EqualTo((object[])[first]));
    }

    /// <summary>
    /// Tabs that do not fit wrap onto more rows: every entry is whole inside the strip, no scroll bar or arrow shows,
    /// the page gets less height, and the plus sits right after the last entry in its row.
    /// </summary>
    [AvaloniaTest]
    public void TabsWrapOntoMoreRows() {
        ShownWindow shown = Show(_narrowWidth);
        double oneRowPageHeight = PageOf(shown).Bounds.Height;
        AddTabs(shown);
        Rect strip = shown.BoundsOf(shown.Strip);
        List<Rect> entries = [.. shown.Entries.Select(shown.BoundsOf)];
        List<Visual> stripParts = [.. shown.Strip.GetVisualDescendants()];
        Assert.That(entries.Select(entry => entry.Top).Distinct().Count(), Is.GreaterThan(1));
        Assert.That(entries, Has.All.Matches<Rect>(entry => entry.Width > 0 && strip.Contains(entry)));
        Assert.That(stripParts.OfType<ScrollBar>().Where(bar => bar.IsEffectivelyVisible), Is.Empty);
        Assert.That(stripParts.OfType<RepeatButton>().Where(arrow => arrow.IsEffectivelyVisible), Is.Empty);
        Assert.That(PageOf(shown).Bounds.Height, Is.LessThan(oneRowPageHeight));
        Rect last = entries[^2];
        Rect plus = entries[^1];
        Assert.That(plus.Top, Is.EqualTo(last.Top));
        Assert.That(plus.Left, Is.EqualTo(last.Right).Within(1));
    }

    /// <summary>
    /// In a desktop window whose first row has no room for a tab beside the content at its two ends, every tab keeps
    /// the width it has in a wide window, and the entries keep clear of that content.
    /// </summary>
    [AvaloniaTest]
    public void NarrowWindowCutsNoTab() {
        ShownWindow wide = ShowInMainWindowWithTabs(_wideWidth);
        ShownWindow narrow = ShowInMainWindowWithTabs(_noTabInTheFirstRowWidth);
        List<double> wideWidths = [.. wide.Shell.Entries.Select(entry => wide.EntryFor(entry).Bounds.Width)];
        List<double> narrowWidths = [.. narrow.Shell.Entries.Select(entry => narrow.EntryFor(entry).Bounds.Width)];
        Assert.That(narrowWidths, Is.EqualTo(wideWidths).Within(0.5));
        AssertEntriesKeepClearOfTheFirstRowsEnds(narrow);
    }

    /// <summary>
    /// In a desktop window whose first row holds one tab at most beside the content at its two ends, the rows after
    /// the first reach on under the content at the right end, and the entries keep clear of that content.
    /// </summary>
    [AvaloniaTest]
    public void LaterRowsUseTheWholeWidth() {
        ShownWindow shown = ShowInMainWindowWithTabs(_fewTabsInTheFirstRowWidth);
        Rect trailing = shown.BoundsOf(PresenterOf(shown, "TrailingPresenter"));
        List<Rect> laterRows = [.. shown.Entries.Select(shown.BoundsOf).Where(entry => entry.Top >= trailing.Bottom)];
        Assert.That(laterRows.Max(entry => entry.Right), Is.GreaterThan(trailing.Left));
        AssertEntriesKeepClearOfTheFirstRowsEnds(shown);
    }

    /// <summary>
    /// In a desktop window, the content before the first tab starts right after the room for the window buttons, and
    /// the content at the right end of the first row starts where the strip says, which ends it at that room.
    /// </summary>
    [AvaloniaTest]
    public void TheFirstRowsEndsSitWhereTheStripPutsThem() {
        ShownWindow shown = ShowInMainWindowWithTabs(_wideWidth);
        Rect strip = shown.BoundsOf(shown.Strip);
        Thickness room = shown.Strip.WindowButtonsRoom;
        Rect leading = shown.BoundsOf(PresenterOf(shown, "LeadingPresenter"));
        Rect trailing = shown.BoundsOf(PresenterOf(shown, "TrailingPresenter"));
        Assert.That(leading.Left - strip.Left, Is.EqualTo(room.Left).Within(0.5));
        Assert.That(trailing.Left - strip.Left, Is.EqualTo(shown.Shell.TabStrip.TrailingLeft).Within(0.5));
        Assert.That(trailing.Right, Is.EqualTo(strip.Right - room.Right).Within(0.5));
    }

    /// <summary>
    /// After tabs are added, closed and moved, the content at the two ends of the first row stays in the strip's panel
    /// at the places the strip gives it, and each entry is drawn at the place that the strip gives its entry.
    /// </summary>
    [AvaloniaTest]
    public void EndsAndPlacesHoldWhenTheEntriesChange() {
        ShownWindow shown = ShowInMainWindowWithTabs(_wideWidth);
        shown.Shell.NewTabCommand.Execute(null);
        shown.Shell.CloseTabCommand.Execute((ITabViewModel)shown.Shell.Entries[0]);
        shown.Shell.MoveTab((ITabViewModel)shown.Shell.Entries[^1], 1);
        shown.Settle();
        ITabStrip tabStrip = shown.Shell.TabStrip;
        StripEntriesPanel panel = shown.Strip.FindControl<StripEntriesPanel>("EntriesPanel")!;
        Rect strip = shown.BoundsOf(shown.Strip);
        ContentPresenter leading = PresenterOf(shown, "LeadingPresenter");
        ContentPresenter trailing = PresenterOf(shown, "TrailingPresenter");
        Assert.That((List<Visual?>)[leading.GetVisualParent(), trailing.GetVisualParent()], Has.All.SameAs(panel));
        Assert.That(shown.BoundsOf(leading).Left - strip.Left,
            Is.EqualTo(shown.Strip.WindowButtonsRoom.Left).Within(0.5));
        Assert.That(shown.BoundsOf(trailing).Left - strip.Left, Is.EqualTo(tabStrip.TrailingLeft).Within(0.5));
        Assert.That(tabStrip.Places.Select(static place => place.Entry), Is.EqualTo(tabStrip.Entries));
        List<StripEntryView> views = [.. tabStrip.Entries.Select(entry =>
            shown.Entries.Single(view => shown.StripEntryOf(view) == entry))];
        List<double> drawnSides = [.. views.Select(shown.BoundsOf).SelectMany(drawn =>
            (double[])[drawn.Left - strip.Left, drawn.Top - strip.Top, drawn.Width, drawn.Height])];
        List<double> placeSides = [.. tabStrip.Places.SelectMany(static place =>
            (double[])[place.Left, place.Top, place.Width, place.Height])];
        Assert.That(drawnSides, Is.EqualTo(placeSides).Within(1));
    }

    /// <summary>
    /// A drag of the last tab, in the last row, onto the left half of the first tab moves it to the first place of the
    /// shell's order, and a drag back onto the plus moves it to the last place.
    /// </summary>
    [AvaloniaTest]
    public void DragMovesATabAcrossRows() {
        ShownWindow shown = ShowWithTabs(_narrowWidth);
        var dragged = (ITabViewModel)shown.Shell.Entries[^1];
        Rect first = shown.BoundsOf(shown.EntryFor(shown.Shell.Entries[0]));
        Assert.That(shown.BoundsOf(shown.EntryFor(dragged)).Top, Is.GreaterThan(first.Bottom - 1));
        shown.Drag(shown.EntryFor(dragged), new(first.Left + first.Width / 4, first.Center.Y));
        Assert.That(shown.Shell.Entries[0], Is.SameAs(dragged));
        shown.Drag(shown.EntryFor(dragged), shown.BoundsOf(shown.Plus).Center);
        Assert.That(shown.Shell.Entries[^1], Is.SameAs(dragged));
        Assert.That(shown.Entries[^1], Is.SameAs(shown.Plus));
    }

    /// <summary>
    /// A drag ends when the strip loses the pointer capture: a move onto another tab after that, with the left button
    /// still down, moves no tab.
    /// </summary>
    [AvaloniaTest]
    public void LostCaptureEndsTheDrag() {
        ShownWindow shown = ShowWithTabs(_wideWidth);
        List<object> order = [.. shown.Shell.Entries];
        IPointer? mouse = null;
        shown.Window.AddHandler(InputElement.PointerPressedEvent, (_, pressed) => mouse = pressed.Pointer,
            RoutingStrategies.Tunnel, true);
        Rect target = shown.BoundsOf(shown.EntryFor(order[3]));
        StartDrag(shown, order[1]);
        mouse!.Capture(null);
        shown.Window.MouseMove(new(target.Left + target.Width / 4, target.Center.Y), RawInputModifiers.LeftMouseButton);
        shown.Window.MouseUp(target.Center, MouseButton.Left);
        shown.Settle();
        Assert.That(shown.Shell.Entries, Is.EqualTo(order));
    }

    /// <summary>
    /// A move with the left button up moves no tab, even when the release after the press on the tab never came.
    /// </summary>
    [AvaloniaTest]
    public void MoveWithTheLeftButtonUpMovesNoTab() {
        ShownWindow shown = ShowWithTabs(_wideWidth);
        List<object> order = [.. shown.Shell.Entries];
        Rect target = shown.BoundsOf(shown.EntryFor(order[3]));
        shown.Window.MouseDown(shown.BoundsOf(shown.EntryFor(order[1])).Center, MouseButton.Left);
        shown.Settle();
        shown.Window.MouseMove(new(target.Left + target.Width / 4, target.Center.Y));
        shown.Window.MouseUp(target.Center, MouseButton.Left);
        shown.Settle();
        Assert.That(shown.Shell.Entries, Is.EqualTo(order));
    }

    /// <summary>
    /// Closing the dragged tab, as Ctrl+W does with the tab that the press selected, ends the drag: a move onto the
    /// right half of another tab after that raises no error and moves no tab.
    /// </summary>
    [AvaloniaTest]
    public void ClosingTheDraggedTabEndsTheDrag() {
        ShownWindow shown = ShowWithTabs(_wideWidth);
        var dragged = (ITabViewModel)shown.Shell.Entries[1];
        List<Exception> errors = [];
        void RecordError(object _, DispatcherUnhandledExceptionEventArgs error) => errors.Add(error.Exception);
        Dispatcher.UIThread.UnhandledException += RecordError;

        try {
            StartDrag(shown, dragged);
            Assert.That(shown.Shell.SelectedTab, Is.SameAs(dragged));
            shown.Shell.CloseSelectedTabCommand.Execute(null);
            shown.Settle();
            List<object> order = [.. shown.Shell.Entries];
            Rect target = shown.BoundsOf(shown.EntryFor(order[3]));
            shown.Window.MouseMove(new(target.Right - target.Width / 4, target.Center.Y),
                RawInputModifiers.LeftMouseButton);
            shown.Window.MouseUp(target.Center, MouseButton.Left);
            shown.Settle();
            Assert.That(errors, Is.Empty);
            Assert.That(shown.Shell.Entries, Is.EqualTo(order));
        } finally {
            Dispatcher.UIThread.UnhandledException -= RecordError;
        }
    }

    /// <summary>
    /// A drag that starts on an Undo item or on the plus moves nothing: the press on the Undo item brings its tab back
    /// in its place, and the press on the plus adds a tab after the last entry.
    /// </summary>
    [AvaloniaTest]
    public void PlusAndUndoItemsDoNotDrag() {
        ShownWindow shown = ShowWithTabs(_wideWidth);
        shown.Shell.CloseTabCommand.Execute((ITabViewModel)shown.Shell.Entries[1]);
        shown.Settle();
        List<object> restored = [.. shown.Shell.Entries
            .Select(entry => entry is IClosedTabViewModel closedTab ? closedTab.ClosedTab : entry)];
        Point firstTab = shown.BoundsOf(shown.EntryFor(restored[0])).Center;
        shown.Drag(shown.EntryFor(shown.Shell.Entries[1]), firstTab);
        Assert.That(shown.Shell.Entries, Is.EqualTo(restored));
        shown.Drag(shown.Plus, firstTab);
        Assert.That(shown.Shell.Entries.SkipLast(1), Is.EqualTo(restored));
        Assert.That(shown.Shell.Entries[^1], Is.SameAs(shown.Shell.SelectedTab));
        Assert.That(shown.Entries[^1], Is.SameAs(shown.Plus));
    }

    /// <summary>
    /// A click with the middle mouse button on a tab closes it and leaves its Undo item in its place.
    /// </summary>
    [AvaloniaTest]
    public void MiddleClickClosesATab() {
        ShownWindow shown = ShowWithTabs(_wideWidth);
        var closed = (ITabViewModel)shown.Shell.Entries[1];
        shown.Click(shown.EntryFor(closed), MouseButton.Middle);
        Assert.That(shown.Shell.Entries[1], Is.InstanceOf<IClosedTabViewModel>());
        Assert.That(((IClosedTabViewModel)shown.Shell.Entries[1]).ClosedTab, Is.SameAs(closed));
    }

    /// <summary>
    /// A closed tab's Undo item shows the word Undo, a click on it brings the tab back to its place, and once its
    /// time is up on the shell's clock it goes.
    /// </summary>
    [AvaloniaTest]
    public void UndoItemRestoresItsTabUntilItsTimeIsUp() {
        ShownWindow shown = ShowWithTabs(_wideWidth);
        var closed = (ITabViewModel)shown.Shell.Entries[1];
        shown.Click(CloseButtonOf(shown.EntryFor(closed)));
        StripEntryView undoItem = shown.EntryFor(shown.Shell.Entries[1]);
        Assert.That(undoItem.GetVisualDescendants().OfType<TextBlock>().Select(text => text.Text),
            Does.Contain("Undo"));
        shown.Click(undoItem);
        Assert.That(shown.Shell.Entries[1], Is.SameAs(closed));
        shown.Click(CloseButtonOf(shown.EntryFor(closed)));
        shown.Test.Clock.Advance(_undoItemLifetime);
        shown.Settle();
        Assert.That(shown.Shell.Entries.OfType<IClosedTabViewModel>(), Is.Empty);
        Assert.That(shown.Entries.Select(shown.EntryOf).OfType<IClosedTabViewModel>(), Is.Empty);
    }

    /// <summary>
    /// Each tab draws its page's symbol.
    /// </summary>
    [AvaloniaTest]
    public void EachTabDrawsASymbol() {
        ShownWindow shown = ShowWithTabs(_wideWidth);
        shown.Shell.OpenSettingsCommand.Execute(null);
        shown.Settle();
        shown.Shell.Entries.Cast<ITabViewModel>().ToList().ForEach(tab => {
            TextBlock symbol = shown.EntryFor(tab).GetVisualDescendants().OfType<TextBlock>()
                .First(text => text.Text == shown.Symbols.TabCharacter(tab));
            Assert.That(symbol.Bounds.Width, Is.GreaterThan(0));
        });
    }

    /// <summary>
    /// Two clicks on the gear leave one tab that shows Settings, and select it.
    /// </summary>
    [AvaloniaTest]
    public void TwoGearClicksLeaveOneSettingsTab() {
        ShownWindow shown = Show(_wideWidth);
        Button gear = shown.ButtonOf(shown.Header.SettingsButton);
        shown.Click(gear);
        shown.Click(shown.Plus);
        shown.Click(gear);
        List<ITabViewModel> settingsTabs = [.. shown.Shell.Entries.Cast<ITabViewModel>()
            .Where(tab => tab.Page.AppPage == AppPage.Settings)];
        Assert.That(settingsTabs, Has.Count.EqualTo(1));
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(settingsTabs[0]));
    }

    /// <summary>
    /// In the desktop window, one double-click on empty strip space maximizes the window and a second restores it,
    /// while a double-click on a tab leaves it as it is.
    /// </summary>
    [AvaloniaTest]
    public void DoubleClickOnEmptyStripSpaceTogglesTheWindow() {
        var shown = ShownWindow.InMainWindow(DesktopShell(), _wideWidth, _windowHeight);
        Rect plus = shown.BoundsOf(shown.Plus);
        Point emptySpace = new(plus.Right + plus.Width * 2, plus.Center.Y);
        shown.DoubleClickAt(shown.BoundsOf(shown.Entries[0]).Center);
        Assert.That(shown.Window.WindowState, Is.EqualTo(WindowState.Normal));
        shown.DoubleClickAt(emptySpace);
        Assert.That(shown.Window.WindowState, Is.EqualTo(WindowState.Maximized));
        shown.DoubleClickAt(emptySpace);
        Assert.That(shown.Window.WindowState, Is.EqualTo(WindowState.Normal));
    }

    /// <summary>
    /// The close button of the strip entry <paramref name="entry"/>.
    /// </summary>
    private static Button CloseButtonOf(StripEntryView entry) =>
        entry.GetVisualDescendants().OfType<Button>().Single(button => button.IsEffectivelyVisible);

    /// <summary>
    /// The drawn page slot of <paramref name="shown"/>.
    /// </summary>
    private static Control PageOf(ShownWindow shown) => shown.Drawn<Control>(shown.PageSlot);

    /// <summary>
    /// The content presenter named <paramref name="name"/> in the drawn tab strip of <paramref name="shown"/>.
    /// </summary>
    private static ContentPresenter PresenterOf(ShownWindow shown, string name) =>
        shown.Strip.FindControl<ContentPresenter>(name)!;

    /// <summary>
    /// Asserts that every entry of the strip of <paramref name="shown"/> lies whole inside the strip and keeps clear of
    /// the content before the first tab and of the content at the right end of the first row, and that the entries
    /// are drawn in the shell's order with the plus last.
    /// </summary>
    private static void AssertEntriesKeepClearOfTheFirstRowsEnds(ShownWindow shown) {
        Rect strip = shown.BoundsOf(shown.Strip);
        Rect leading = shown.BoundsOf(PresenterOf(shown, "LeadingPresenter"));
        Rect trailing = shown.BoundsOf(PresenterOf(shown, "TrailingPresenter"));
        Assert.That(shown.Entries.Select(shown.BoundsOf), Has.All.Matches<Rect>(entry =>
            strip.Contains(entry) && !entry.Intersects(leading) && !entry.Intersects(trailing)));
        Assert.That(shown.Entries.Select(shown.EntryOf).SkipLast(1), Is.EqualTo(shown.Shell.Entries));
        Assert.That(shown.Entries[^1], Is.SameAs(shown.Plus));
    }

    /// <summary>
    /// Presses the left mouse button over the middle of the strip entry of <paramref name="entry"/> and moves the
    /// pointer within that entry, with the button held, far enough to start a drag.
    /// </summary>
    private static void StartDrag(ShownWindow shown, object entry) {
        Point start = shown.BoundsOf(shown.EntryFor(entry)).Center;
        shown.Window.MouseDown(start, MouseButton.Left);
        shown.Window.MouseMove(start + new Vector(_pastTheDragThreshold, 0), RawInputModifiers.LeftMouseButton);
        shown.Settle();
    }

    /// <summary>
    /// A new English desktop test shell.
    /// </summary>
    private static TestShell DesktopShell() =>
        TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop);

    /// <summary>
    /// Shows the drawn tree of a new English desktop shell alone in a test window of <paramref name="width"/>.
    /// </summary>
    private static ShownWindow Show(double width) => ShownWindow.Alone(DesktopShell(), width, _windowHeight);

    /// <summary>
    /// Shows the drawn tree of a new English desktop shell in a <see cref="MainWindow"/> of <paramref name="width"/>,
    /// with <see cref="_addedTabs"/> tabs added.
    /// </summary>
    private static ShownWindow ShowInMainWindowWithTabs(double width) {
        var shown = ShownWindow.InMainWindow(DesktopShell(), width, _windowHeight);
        AddTabs(shown);
        return shown;
    }

    /// <summary>
    /// Shows the drawn tree as <see cref="Show"/> does, with tabs added until it holds more than one row at
    /// <see cref="_narrowWidth"/>.
    /// </summary>
    private static ShownWindow ShowWithTabs(double width) {
        ShownWindow shown = Show(width);
        AddTabs(shown);
        return shown;
    }

    /// <summary>
    /// Adds <see cref="_addedTabs"/> tabs to the shell of <paramref name="shown"/>.
    /// </summary>
    private static void AddTabs(ShownWindow shown) {
        Enumerable.Range(0, _addedTabs).ToList().ForEach(_ => shown.Shell.NewTabCommand.Execute(null));
        shown.Settle();
    }
}