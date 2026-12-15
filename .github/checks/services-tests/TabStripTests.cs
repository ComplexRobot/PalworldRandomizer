using NUnit.Framework;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Input;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Strip;
using PalworldRandomizer.Presentation.ViewModels;

namespace ServicesTests;

/// <summary>
/// Tests of the tab strip of a shell with two tabs, with no UI: the pointer's presses, moves and releases at points of
/// a known measurement, the entry the strip marks as selected and the window it switches. Each test runs on an instance
/// of its own.
/// </summary>
[FixtureLifeCycle(LifeCycle.InstancePerTestCase)]
public sealed class TabStripTests {
    /// <summary>
    /// English texts for the tests.
    /// </summary>
    private const string English = "WindowTitle: Palworld Randomizer\nNewTabPageName: New Tab\n"
        + "SettingsPageName: Settings\nDesktopBuild: Desktop\n";

    /// <summary>
    /// The version of the build in the tests.
    /// </summary>
    private const string Version = "1.2.3";

    /// <summary>
    /// The width of the strip, which holds every entry in its first row with empty space after the plus.
    /// </summary>
    private const double StripWidth = 600;

    /// <summary>
    /// The width of each entry.
    /// </summary>
    private const double EntryWidth = 100;

    /// <summary>
    /// The height of each entry and of the row.
    /// </summary>
    private const double RowHeight = 36;

    /// <summary>
    /// The width of the content before the first tab.
    /// </summary>
    private const double LeadingWidth = 40;

    /// <summary>
    /// The width of the content at the right end of the first row.
    /// </summary>
    private const double TrailingWidth = 60;

    /// <summary>
    /// How far a move goes within the pressed tab, which is far enough to start a drag.
    /// </summary>
    private const double PastTheDragThreshold = 10;

    /// <summary>
    /// A point in the row between the plus and the content at the right end.
    /// </summary>
    private static readonly StripPoint EmptySpace = new(450, RowHeight / 2);

    /// <summary>
    /// The shell whose strip is tested, with two tabs, the second one selected.
    /// </summary>
    private readonly ShellViewModel shell;

    /// <summary>
    /// The strip under test, measured once.
    /// </summary>
    private readonly ITabStrip strip;

    /// <summary>
    /// The window that the strip switches.
    /// </summary>
    private readonly TestWindow window = new();

    /// <summary>
    /// Builds the shell with a second tab on the English test texts, connects the test window to its strip and
    /// measures the strip.
    /// </summary>
    public TabStripTests() {
        SetupSettings settings = new();
        LocalizedTexts texts = new(new Texts(settings, new Dictionary<string, string> { ["en"] = English }));
        shell = new(texts, new LanguageSelectorViewModel(settings, new LanguageList()), TimeProvider.System, Version,
            BuildKind.Desktop);
        shell.NewTabCommand.Execute(null);
        strip = shell.TabStrip;
        strip.Connect(window);
        strip.Measure(new(StripWidth, [.. strip.Entries.Select(_ => new EntrySize(EntryWidth, RowHeight))], 0, 0,
            LeadingWidth, TrailingWidth));
    }

    /// <summary>
    /// A left press on a tab's place selects the tab, and the strip then marks that entry alone as selected.
    /// </summary>
    [Test]
    public void ALeftPressSelectsTheTabUnderThePoint() {
        var first = (ITabViewModel)shell.Entries[0];
        strip.Press(PointerButton.Left, CenterOf(0), 1);
        Assert.That(shell.SelectedTab, Is.SameAs(first));
        Assert.That(strip.Entries.Select(strip.IsSelected), Is.EqualTo((bool[])[true, false, false]));
    }

    /// <summary>
    /// A release of the middle button over a tab closes it and leaves its Undo item, and a release of the left button
    /// over a tab closes nothing.
    /// </summary>
    [Test]
    public void AMiddleReleaseOverATabClosesIt() {
        var second = (ITabViewModel)shell.Entries[1];
        strip.Release(PointerButton.Left, CenterOf(0));
        strip.Release(PointerButton.Middle, CenterOf(1));
        Assert.That(shell.Entries[0], Is.InstanceOf<ITabViewModel>());
        Assert.That(((IClosedTabViewModel)shell.Entries[1]).ClosedTab, Is.SameAs(second));
    }

    /// <summary>
    /// Every second left press in a row on empty strip space switches the window, from normal to maximized and back.
    /// </summary>
    [Test]
    public void ADoubleClickOnEmptySpaceSwitchesTheWindow() {
        strip.Press(PointerButton.Left, EmptySpace, 1);
        Assert.That(window.IsMaximized, Is.False);
        strip.Press(PointerButton.Left, EmptySpace, 2);
        Assert.That(window.IsMaximized, Is.True);
        strip.Press(PointerButton.Left, EmptySpace, 3);
        strip.Press(PointerButton.Left, EmptySpace, 4);
        Assert.That(window.IsMaximized, Is.False);
    }

    /// <summary>
    /// A double-click on an entry, on the content before the first tab or on the content at the right end leaves the
    /// window as it is, and so does a double-click of the right button on empty strip space.
    /// </summary>
    [Test]
    public void ADoubleClickElsewhereLeavesTheWindow() {
        strip.Press(PointerButton.Left, CenterOf(2), 2);
        strip.Press(PointerButton.Left, new(LeadingWidth / 2, RowHeight / 2), 2);
        strip.Press(PointerButton.Left, new(StripWidth - TrailingWidth / 2, RowHeight / 2), 2);
        strip.Press(PointerButton.Right, EmptySpace, 2);
        Assert.That(window.IsMaximized, Is.False);
    }

    /// <summary>
    /// A drag of the first tab onto the right half of the second moves it after the second.
    /// </summary>
    [Test]
    public void ADragOntoTheRightHalfOfATabMovesTheTabAfterIt() {
        var first = (ITabViewModel)shell.Entries[0];
        strip.Press(PointerButton.Left, CenterOf(0), 1);
        strip.Move(new(CenterOf(0).Left + PastTheDragThreshold, RowHeight / 2), true);
        strip.Move(new(CenterOf(1).Left + EntryWidth / 4, RowHeight / 2), true);
        Assert.That(shell.Entries[1], Is.SameAs(first));
    }

    /// <summary>
    /// When a tab closes, the place of its entry leaves the strip at once, before the UI measures again, and the
    /// entries that stay keep their places.
    /// </summary>
    [Test]
    public void AClosedTabsPlaceLeavesBeforeTheNextMeasurement() {
        StripEntry closed = strip.Entries[0];
        shell.CloseTabCommand.Execute(closed.Tab);
        Assert.That(strip.Entries, Does.Not.Contain(closed));
        Assert.That(strip.Places.Select(place => place.Entry), Is.EqualTo(strip.Entries.Skip(1)));
        Assert.That(strip.Places.Select(place => place.Left), Is.EqualTo((double[])[
            LeadingWidth + EntryWidth, LeadingWidth + 2 * EntryWidth]));
        Assert.That(strip.Height, Is.EqualTo(RowHeight));
    }

    /// <summary>
    /// The content at the right end of the first row starts in from the strip's right side by its width.
    /// </summary>
    [Test]
    public void TheTrailingContentEndsAtTheRightSide() =>
        Assert.That(strip.TrailingLeft, Is.EqualTo(StripWidth - TrailingWidth));

    /// <summary>
    /// The middle of the place of the entry at <paramref name="index"/>.
    /// </summary>
    private static StripPoint CenterOf(int index) => new(LeadingWidth + index * EntryWidth + EntryWidth / 2,
        RowHeight / 2);

    /// <summary>
    /// A window that only keeps whether it is maximized.
    /// </summary>
    private sealed class TestWindow : IMaximizableWindow {
        /// <inheritdoc/>
        public bool IsMaximized { get; set; }
    }
}