using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using Avalonia.VisualTree;
using Dock.Avalonia.Controls;
using FluentIcons.Avalonia;
using NUnit.Framework;
using PalworldRandomizer.ViewModels;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Headless tests of the tab strip in the main view of a test shell.
/// </summary>
public sealed class TabStripViewTests {
    /// <summary>
    /// The width of a test window that holds about four tabs in a row.
    /// </summary>
    private const double NarrowWidth = 640;

    /// <summary>
    /// The width of a test window that holds many tabs in a row.
    /// </summary>
    private const double WideWidth = 1200;

    /// <summary>
    /// The height of the test windows.
    /// </summary>
    private const double WindowHeight = 600;

    /// <summary>
    /// How many tabs the tests that wrap the strip add to the one the shell starts with.
    /// </summary>
    private const int AddedTabs = 9;

    /// <summary>
    /// How long an Undo item stays in the strip.
    /// </summary>
    private static readonly TimeSpan UndoItemLifetime = TimeSpan.FromSeconds(30);

    /// <summary>
    /// The strip draws the shell's entries in the shell's order, row by row, with the plus last.
    /// </summary>
    [AvaloniaTest]
    public void EntriesAreDrawnInTheShellsOrder() {
        ShownMainView shown = ShowWithTabs(NarrowWidth);
        shown.Shell.CloseTabCommand.Execute((ITabViewModel)shown.Shell.Entries[2]);
        shown.Settle();
        Assert.That(shown.Entries.Select(ShownMainView.EntryOf).SkipLast(1), Is.EqualTo(shown.Shell.Entries));
        Assert.That(ShownMainView.EntryOf(shown.Entries[^1]), Is.InstanceOf<PlusEntry>());
    }

    /// <summary>
    /// A click on the plus adds a tab after the last entry and selects it.
    /// </summary>
    [AvaloniaTest]
    public void PlusAddsATab() {
        ShownMainView shown = Show(WideWidth);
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
        ShownMainView shown = ShowWithTabs(WideWidth);
        var first = (ITabViewModel)shown.Shell.Entries[0];
        shown.Click(shown.EntryFor(first));
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(first));
        Assert.That(shown.Entries.Where(entry => entry.IsSelected).Select(ShownMainView.EntryOf),
            Is.EqualTo((object[])[first]));
    }

    /// <summary>
    /// Tabs that do not fit wrap onto more rows: every entry is whole inside the strip, no scroll bar or arrow shows,
    /// the page gets less height, and the plus sits right after the last entry in its row.
    /// </summary>
    [AvaloniaTest]
    public void TabsWrapOntoMoreRows() {
        ShownMainView shown = Show(NarrowWidth);
        double oneRowPageHeight = shown.Named<ContentControl>("Page").Bounds.Height;
        AddTabs(shown);
        Rect strip = shown.BoundsOf(shown.Named<TabStripView>("TabStrip"));
        List<Rect> entries = [.. shown.Entries.Select(shown.BoundsOf)];
        List<Visual> stripParts = [.. shown.Named<TabStripView>("TabStrip").GetVisualDescendants()];
        Assert.That(entries.Select(entry => entry.Top).Distinct().Count(), Is.GreaterThan(1));
        Assert.That(entries, Has.All.Matches<Rect>(entry => entry.Width > 0 && strip.Contains(entry)));
        Assert.That(stripParts.OfType<ScrollBar>().Where(bar => bar.IsEffectivelyVisible), Is.Empty);
        Assert.That(stripParts.OfType<RepeatButton>().Where(arrow => arrow.IsEffectivelyVisible), Is.Empty);
        Assert.That(shown.Named<ContentControl>("Page").Bounds.Height, Is.LessThan(oneRowPageHeight));
        Rect last = entries[^2];
        Rect plus = entries[^1];
        Assert.That(plus.Top, Is.EqualTo(last.Top));
        Assert.That(plus.Left, Is.EqualTo(last.Right).Within(1));
    }

    /// <summary>
    /// A drag of the last tab, in the last row, onto the left half of the first tab moves it to the first place of the
    /// shell's order, and a drag back onto the plus moves it to the last place.
    /// </summary>
    [AvaloniaTest]
    public void DragMovesATabAcrossRows() {
        ShownMainView shown = ShowWithTabs(NarrowWidth);
        var dragged = (ITabViewModel)shown.Shell.Entries[^1];
        Rect first = shown.BoundsOf(shown.EntryFor(shown.Shell.Entries[0]));
        Assert.That(shown.BoundsOf(shown.EntryFor(dragged)).Top, Is.GreaterThan(first.Bottom - 1));
        shown.Drag(shown.EntryFor(dragged), new(first.Left + first.Width / 4, first.Center.Y));
        Assert.That(shown.Shell.Entries[0], Is.SameAs(dragged));
        shown.Drag(shown.EntryFor(dragged), shown.BoundsOf(shown.Plus).Center);
        Assert.That(shown.Shell.Entries[^1], Is.SameAs(dragged));
        Assert.That(ShownMainView.EntryOf(shown.Entries[^1]), Is.InstanceOf<PlusEntry>());
    }

    /// <summary>
    /// A drag that starts on an Undo item or on the plus moves nothing: the press on the Undo item brings its tab back
    /// in its place, and the press on the plus adds a tab after the last entry.
    /// </summary>
    [AvaloniaTest]
    public void PlusAndUndoItemsDoNotDrag() {
        ShownMainView shown = ShowWithTabs(WideWidth);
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
        Assert.That(ShownMainView.EntryOf(shown.Entries[^1]), Is.InstanceOf<PlusEntry>());
    }

    /// <summary>
    /// A click with the middle mouse button on a tab closes it and leaves its Undo item in its place.
    /// </summary>
    [AvaloniaTest]
    public void MiddleClickClosesATab() {
        ShownMainView shown = ShowWithTabs(WideWidth);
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
        ShownMainView shown = ShowWithTabs(WideWidth);
        var closed = (ITabViewModel)shown.Shell.Entries[1];
        shown.Click(CloseButtonOf(shown.EntryFor(closed)));
        DocumentTabStripItem undoItem = shown.EntryFor(shown.Shell.Entries[1]);
        Assert.That(undoItem.GetVisualDescendants().OfType<TextBlock>().Select(text => text.Text),
            Does.Contain("Undo"));
        shown.Click(undoItem);
        Assert.That(shown.Shell.Entries[1], Is.SameAs(closed));
        shown.Click(CloseButtonOf(shown.EntryFor(closed)));
        shown.Test.Clock.Advance(UndoItemLifetime);
        shown.Settle();
        Assert.That(shown.Shell.Entries.OfType<IClosedTabViewModel>(), Is.Empty);
        Assert.That(shown.Entries.Select(ShownMainView.EntryOf).OfType<IClosedTabViewModel>(), Is.Empty);
    }

    /// <summary>
    /// Each tab draws its page's symbol.
    /// </summary>
    [AvaloniaTest]
    public void EachTabDrawsASymbol() {
        ShownMainView shown = ShowWithTabs(WideWidth);
        shown.Shell.OpenSettingsCommand.Execute(null);
        shown.Settle();
        shown.Shell.Entries.Cast<ITabViewModel>().ToList().ForEach(tab => {
            SymbolIcon symbol = shown.EntryFor(tab).GetVisualDescendants().OfType<SymbolIcon>()
                .First(icon => icon.Symbol == tab.Symbol);
            Assert.That(symbol.Bounds.Width, Is.GreaterThan(0));
        });
    }

    /// <summary>
    /// Two clicks on the gear leave one tab that shows Settings, and select it.
    /// </summary>
    [AvaloniaTest]
    public void TwoGearClicksLeaveOneSettingsTab() {
        ShownMainView shown = Show(WideWidth);
        shown.Click(shown.Named<Button>("Gear"));
        shown.Click(shown.Plus);
        shown.Click(shown.Named<Button>("Gear"));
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
        var shown = ShownMainView.InMainWindow(TestShell.Create(ShellTestData.English(),
            ShellTestData.Version, BuildKind.Desktop), WideWidth, WindowHeight);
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
    private static Button CloseButtonOf(DocumentTabStripItem entry) =>
        entry.GetVisualDescendants().OfType<Button>().Single(button => button.IsEffectivelyVisible);

    /// <summary>
    /// Shows a main view of a new English desktop shell alone in a test window of <paramref name="width"/>.
    /// </summary>
    private static ShownMainView Show(double width) => ShownMainView.Alone(
        TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop), width, WindowHeight);

    /// <summary>
    /// Shows a main view as <see cref="Show"/> does, with tabs added until it holds more than one row at
    /// <see cref="NarrowWidth"/>.
    /// </summary>
    private static ShownMainView ShowWithTabs(double width) {
        ShownMainView shown = Show(width);
        AddTabs(shown);
        return shown;
    }

    /// <summary>
    /// Adds <see cref="AddedTabs"/> tabs to the shell of <paramref name="shown"/>.
    /// </summary>
    private static void AddTabs(ShownMainView shown) {
        Enumerable.Range(0, AddedTabs).ToList().ForEach(_ => shown.Shell.NewTabCommand.Execute(null));
        shown.Settle();
    }
}