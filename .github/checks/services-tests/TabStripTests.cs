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
    private const string _english = "WindowTitle: Palworld Randomizer\nNewTabPageName: New Tab\n"
        + "SettingsPageName: Settings\nDesktopBuild: Desktop\n";

    /// <summary>
    /// The version of the build in the tests.
    /// </summary>
    private const string _version = "1.2.3";

    /// <summary>
    /// The width of the strip, which holds every entry in its first row with empty space after the plus.
    /// </summary>
    private const double _stripWidth = 600;

    /// <summary>
    /// The width of each entry.
    /// </summary>
    private const double _entryWidth = 100;

    /// <summary>
    /// The height of each entry and of the row.
    /// </summary>
    private const double _rowHeight = 36;

    /// <summary>
    /// The width of the content before the first tab.
    /// </summary>
    private const double _leadingWidth = 40;

    /// <summary>
    /// The width of the content at the right end of the first row.
    /// </summary>
    private const double _trailingWidth = 60;

    /// <summary>
    /// How far a move goes within the pressed tab, which is far enough to start a drag.
    /// </summary>
    private const double _pastTheDragThreshold = 10;

    /// <summary>
    /// A point in the row between the plus and the content at the right end.
    /// </summary>
    private static readonly StripPoint _emptySpace = new(450, _rowHeight / 2);

    /// <summary>
    /// The shell whose strip is tested, with two tabs, the second one selected.
    /// </summary>
    private readonly ShellViewModel _shell;

    /// <summary>
    /// The strip under test, measured once.
    /// </summary>
    private readonly ITabStrip _strip;

    /// <summary>
    /// The window that the strip switches.
    /// </summary>
    private readonly TestWindow _window = new();

    /// <summary>
    /// Builds the shell with a second tab on the English test texts, connects the test window to its strip and
    /// measures the strip.
    /// </summary>
    public TabStripTests() {
        SetupSettings settings = new();
        LocalizedTexts texts = new(new Texts(settings, new Dictionary<string, string> { ["en"] = _english }));
        _shell = new(texts, new LanguageSelectorViewModel(settings, new LanguageList()), TimeProvider.System, _version,
            BuildKind.Desktop);
        _shell.NewTabCommand.Execute(null);
        _strip = _shell.TabStrip;
        _strip.Connect(_window);
        _strip.Measure(new(_stripWidth, [.. _strip.Entries.Select(_ => new EntrySize(_entryWidth, _rowHeight))], 0, 0,
            _leadingWidth, _trailingWidth));
    }

    /// <summary>
    /// A left press on a tab's place selects the tab, and the strip then marks that entry alone as selected.
    /// </summary>
    [Test]
    public void ALeftPressSelectsTheTabUnderThePoint() {
        var first = (ITabViewModel)_shell.Entries[0];
        _strip.Press(PointerButton.Left, CenterOf(0), 1);
        Assert.That(_shell.SelectedTab, Is.SameAs(first));
        Assert.That(_strip.Entries.Select(_strip.IsSelected), Is.EqualTo((bool[])[true, false, false]));
    }

    /// <summary>
    /// Choosing an entry without a point does what a left press on it does: it selects a tab, brings back the tab of an
    /// Undo item and adds one tab for the plus. It starts no drag, so a later move with the button down moves no tab.
    /// </summary>
    [Test]
    public void ChoosingAnEntryDoesWhatALeftPressDoesWithoutADrag() {
        var first = (ITabViewModel)_shell.Entries[0];
        var second = (ITabViewModel)_shell.Entries[1];
        _strip.Choose(_strip.Entries[0]);
        Assert.That(_shell.SelectedTab, Is.SameAs(first));
        _strip.Move(CenterOf(1), true);
        _strip.Move(new(CenterOf(1).Left + _pastTheDragThreshold, _rowHeight / 2), true);
        Assert.That(_shell.Entries, Is.EqualTo((List<object>)[first, second]));
        _shell.CloseTabCommand.Execute(second);
        _strip.Choose(_strip.Entries[1]);
        Assert.That(_shell.Entries, Is.EqualTo((List<object>)[first, second]));
        Assert.That(_shell.SelectedTab, Is.SameAs(second));
        _strip.Choose(_strip.Entries[^1]);
        Assert.That(_shell.Entries, Has.Count.EqualTo(3));
        Assert.That(_shell.SelectedTab, Is.SameAs(_shell.Entries[^1]));
    }

    /// <summary>
    /// A release of the middle button over a tab closes it and leaves its Undo item, and a release of the left button
    /// over a tab closes nothing.
    /// </summary>
    [Test]
    public void AMiddleReleaseOverATabClosesIt() {
        var second = (ITabViewModel)_shell.Entries[1];
        _strip.Release(PointerButton.Left, CenterOf(0));
        _strip.Release(PointerButton.Middle, CenterOf(1));
        Assert.That(_shell.Entries[0], Is.InstanceOf<ITabViewModel>());
        Assert.That(((IClosedTabViewModel)_shell.Entries[1]).ClosedTab, Is.SameAs(second));
    }

    /// <summary>
    /// Every second left press in a row on empty strip space switches the window, from normal to maximized and back.
    /// </summary>
    [Test]
    public void ADoubleClickOnEmptySpaceSwitchesTheWindow() {
        _strip.Press(PointerButton.Left, _emptySpace, 1);
        Assert.That(_window.IsMaximized, Is.False);
        _strip.Press(PointerButton.Left, _emptySpace, 2);
        Assert.That(_window.IsMaximized, Is.True);
        _strip.Press(PointerButton.Left, _emptySpace, 3);
        _strip.Press(PointerButton.Left, _emptySpace, 4);
        Assert.That(_window.IsMaximized, Is.False);
    }

    /// <summary>
    /// A double-click on an entry, on the content before the first tab or on the content at the right end leaves the
    /// window as it is, and so does a double-click of the right button on empty strip space.
    /// </summary>
    [Test]
    public void ADoubleClickElsewhereLeavesTheWindow() {
        _strip.Press(PointerButton.Left, CenterOf(2), 2);
        _strip.Press(PointerButton.Left, new(_leadingWidth / 2, _rowHeight / 2), 2);
        _strip.Press(PointerButton.Left, new(_stripWidth - _trailingWidth / 2, _rowHeight / 2), 2);
        _strip.Press(PointerButton.Right, _emptySpace, 2);
        Assert.That(_window.IsMaximized, Is.False);
    }

    /// <summary>
    /// A drag of the first tab onto the right half of the second moves it after the second.
    /// </summary>
    [Test]
    public void ADragOntoTheRightHalfOfATabMovesTheTabAfterIt() {
        var first = (ITabViewModel)_shell.Entries[0];
        _strip.Press(PointerButton.Left, CenterOf(0), 1);
        _strip.Move(new(CenterOf(0).Left + _pastTheDragThreshold, _rowHeight / 2), true);
        _strip.Move(new(CenterOf(1).Left + _entryWidth / 4, _rowHeight / 2), true);
        Assert.That(_shell.Entries[1], Is.SameAs(first));
    }

    /// <summary>
    /// When a tab closes, the place of its entry leaves the strip at once, before the UI measures again, and the
    /// entries that stay keep their places.
    /// </summary>
    [Test]
    public void AClosedTabsPlaceLeavesBeforeTheNextMeasurement() {
        StripEntry closed = _strip.Entries[0];
        _shell.CloseTabCommand.Execute(closed.Tab);
        Assert.That(_strip.Entries, Does.Not.Contain(closed));
        Assert.That(_strip.Places.Select(place => place.Entry), Is.EqualTo(_strip.Entries.Skip(1)));
        Assert.That(_strip.Places.Select(place => place.Left), Is.EqualTo((double[])[
            _leadingWidth + _entryWidth, _leadingWidth + 2 * _entryWidth]));
        Assert.That(_strip.Height, Is.EqualTo(_rowHeight));
    }

    /// <summary>
    /// The content at the right end of the first row starts in from the strip's right side by its width.
    /// </summary>
    [Test]
    public void TheTrailingContentEndsAtTheRightSide() =>
        Assert.That(_strip.TrailingLeft, Is.EqualTo(_stripWidth - _trailingWidth));

    /// <summary>
    /// The middle of the place of the entry at <paramref name="index"/>.
    /// </summary>
    private static StripPoint CenterOf(int index) => new(_leadingWidth + index * _entryWidth + _entryWidth / 2,
        _rowHeight / 2);

    /// <summary>
    /// A window that only keeps whether it is maximized.
    /// </summary>
    private sealed class TestWindow : IMaximizableWindow {
        /// <inheritdoc/>
        public bool IsMaximized { get; set; }
    }
}