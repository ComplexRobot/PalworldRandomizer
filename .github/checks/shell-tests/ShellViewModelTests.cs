using NUnit.Framework;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Plain tests of the shell's tabs, Undo items, commands and title row values.
/// </summary>
public sealed class ShellViewModelTests {
    /// <summary>
    /// How long an Undo item stays in the strip.
    /// </summary>
    private static readonly TimeSpan _undoItemLifetime = TimeSpan.FromSeconds(30);

    /// <summary>
    /// The time between two closes in the tests of the Undo items.
    /// </summary>
    private static readonly TimeSpan _timeBetweenCloses = TimeSpan.FromSeconds(10);

    /// <summary>
    /// A shell in English with <paramref name="count"/> tabs that show the New Tab page, the last one selected.
    /// </summary>
    private static TestShell ShellWithTabs(int count) {
        var test = TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop);

        for (int tab = 1; tab < count; tab++) {
            test.Shell.NewTabCommand.Execute(null);
        }

        return test;
    }

    /// <summary>
    /// The tabs of the shell's strip in their order, without the Undo items.
    /// </summary>
    private static List<ITabViewModel> Tabs(ShellViewModel shell) => [.. shell.Entries.OfType<ITabViewModel>()];

    /// <summary>
    /// Chooses <paramref name="appPage"/> on the New Tab page that <paramref name="tab"/> shows.
    /// </summary>
    private static void Choose(ITabViewModel tab, AppPage appPage) {
        var page = (INewTabPageViewModel)tab.Page;
        page.ChoosePageCommand.Execute(page.MatchingPages.Single(choice => choice.AppPage == appPage));
    }

    /// <summary>
    /// The shell starts with one tab, which is selected and shows the New Tab page.
    /// </summary>
    [Test]
    public void StartsWithOneNewTabPage() {
        ShellViewModel shell = ShellWithTabs(1).Shell;
        Assert.That(shell.Entries, Is.EqualTo((object[])[shell.SelectedTab]));
        Assert.That(shell.SelectedTab.Page, Is.InstanceOf<INewTabPageViewModel>());
    }

    /// <summary>
    /// The plus adds a tab with the New Tab page after the last entry, an Undo item here, and selects it.
    /// </summary>
    [Test]
    public void NewTabGoesAfterTheLastEntryAndIsSelected() {
        ShellViewModel shell = ShellWithTabs(2).Shell;
        shell.CloseSelectedTabCommand.Execute(null);
        shell.NewTabCommand.Execute(null);
        Assert.That(shell.Entries, Has.Count.EqualTo(3));
        Assert.That(shell.Entries[1], Is.InstanceOf<IClosedTabViewModel>());
        Assert.That(shell.Entries[2], Is.SameAs(shell.SelectedTab));
        Assert.That(shell.SelectedTab.Page, Is.InstanceOf<INewTabPageViewModel>());
    }

    /// <summary>
    /// Closing the selected tab leaves its Undo item in its place and selects the tab to the right, or the one to
    /// the left when no tab is to the right.
    /// </summary>
    [Test]
    public void ClosingLeavesAnUndoItemAndMovesTheSelection() {
        ShellViewModel shell = ShellWithTabs(3).Shell;
        List<ITabViewModel> tabs = Tabs(shell);
        shell.SelectedTab = tabs[1];
        shell.CloseTabCommand.Execute(tabs[1]);
        Assert.That(shell.Entries[1], Is.InstanceOf<IClosedTabViewModel>());
        Assert.That(((IClosedTabViewModel)shell.Entries[1]).ClosedTab, Is.SameAs(tabs[1]));
        Assert.That(shell.SelectedTab, Is.SameAs(tabs[2]));
        shell.CloseTabCommand.Execute(tabs[2]);
        Assert.That(shell.SelectedTab, Is.SameAs(tabs[0]));
        Assert.That(shell.Entries, Has.Count.EqualTo(3));
    }

    /// <summary>
    /// Closing a tab that is not selected keeps the selection.
    /// </summary>
    [Test]
    public void ClosingAnotherTabKeepsTheSelection() {
        ShellViewModel shell = ShellWithTabs(3).Shell;
        List<ITabViewModel> tabs = Tabs(shell);
        shell.CloseTabCommand.Execute(tabs[0]);
        Assert.That(shell.SelectedTab, Is.SameAs(tabs[2]));
    }

    /// <summary>
    /// Closing the only tab opens a fresh New Tab page right after its Undo item and selects it.
    /// </summary>
    [Test]
    public void ClosingTheOnlyTabOpensANewTabPageAfterItsUndoItem() {
        ShellViewModel shell = ShellWithTabs(2).Shell;
        List<ITabViewModel> tabs = Tabs(shell);
        shell.CloseTabCommand.Execute(tabs[1]);
        shell.CloseTabCommand.Execute(tabs[0]);
        Assert.That(shell.Entries, Has.Count.EqualTo(3));
        Assert.That(((IClosedTabViewModel)shell.Entries[0]).ClosedTab, Is.SameAs(tabs[0]));
        Assert.That(shell.Entries[1], Is.SameAs(shell.SelectedTab));
        Assert.That(((IClosedTabViewModel)shell.Entries[2]).ClosedTab, Is.SameAs(tabs[1]));
        Assert.That(tabs, Does.Not.Contain(shell.SelectedTab));
        Assert.That(shell.SelectedTab.Page, Is.InstanceOf<INewTabPageViewModel>());
    }

    /// <summary>
    /// Each Undo item leaves the strip once its own 30 seconds have passed on the shell's clock.
    /// </summary>
    [Test]
    public void EachUndoItemGoesAfterItsOwnThirtySeconds() {
        TestShell test = ShellWithTabs(3);
        List<ITabViewModel> tabs = Tabs(test.Shell);
        test.Shell.CloseTabCommand.Execute(tabs[0]);
        test.Clock.Advance(_timeBetweenCloses);
        test.Shell.CloseTabCommand.Execute(tabs[1]);
        test.Clock.Advance(_undoItemLifetime - _timeBetweenCloses - TimeSpan.FromSeconds(1));
        Assert.That(test.Shell.Entries, Has.Count.EqualTo(3));
        test.Clock.Advance(TimeSpan.FromSeconds(1));
        Assert.That(test.Shell.Entries, Has.Count.EqualTo(2));
        Assert.That(((IClosedTabViewModel)test.Shell.Entries[0]).ClosedTab, Is.SameAs(tabs[1]));
        test.Clock.Advance(_timeBetweenCloses);
        Assert.That(test.Shell.Entries, Is.EqualTo((object[])[tabs[2]]));
    }

    /// <summary>
    /// A restored tab comes back at its Undo item's place, which moved when an earlier item left, with its page and
    /// history, and gets selected. Its Undo item does not come back when its time has passed.
    /// </summary>
    [Test]
    public void RestoredTabReturnsAtItsPlaceWithItsPageAndHistory() {
        TestShell test = ShellWithTabs(3);
        List<ITabViewModel> tabs = Tabs(test.Shell);
        Choose(tabs[1], AppPage.SpawnEditor);
        IPageViewModel page = tabs[1].Page;
        HistoryEntry subpage = new("Subpage");
        page.History.Add(subpage);
        test.Shell.CloseTabCommand.Execute(tabs[0]);
        test.Clock.Advance(_timeBetweenCloses);
        test.Shell.CloseTabCommand.Execute(tabs[1]);
        test.Clock.Advance(_undoItemLifetime - _timeBetweenCloses);
        test.Shell.RestoreTabCommand.Execute((IClosedTabViewModel)test.Shell.Entries[0]);
        Assert.That(test.Shell.Entries, Is.EqualTo((object[])[tabs[1], tabs[2]]));
        Assert.That(test.Shell.SelectedTab, Is.SameAs(tabs[1]));
        Assert.That(tabs[1].Page, Is.SameAs(page));
        Assert.That(page.History.Current, Is.SameAs(subpage));
        test.Clock.Advance(_undoItemLifetime);
        Assert.That(test.Shell.Entries, Is.EqualTo((object[])[tabs[1], tabs[2]]));
    }

    /// <summary>
    /// The command of Ctrl+Shift+T brings back the tab closed last that still has its Undo item, and does nothing
    /// when no Undo item is left.
    /// </summary>
    [Test]
    public void RestoreLastClosedTabBringsBackTheTabClosedLast() {
        TestShell test = ShellWithTabs(3);
        List<ITabViewModel> tabs = Tabs(test.Shell);
        test.Shell.CloseTabCommand.Execute(tabs[0]);
        test.Shell.CloseTabCommand.Execute(tabs[1]);
        test.Shell.RestoreLastClosedTabCommand.Execute(null);
        Assert.That(test.Shell.Entries[1], Is.SameAs(tabs[1]));
        Assert.That(test.Shell.SelectedTab, Is.SameAs(tabs[1]));
        test.Shell.RestoreLastClosedTabCommand.Execute(null);
        test.Shell.RestoreLastClosedTabCommand.Execute(null);
        Assert.That(test.Shell.Entries, Is.EqualTo(tabs));
        Assert.That(test.Shell.SelectedTab, Is.SameAs(tabs[0]));
        test.Shell.CloseTabCommand.Execute(tabs[2]);
        test.Clock.Advance(_undoItemLifetime);
        test.Shell.RestoreLastClosedTabCommand.Execute(null);
        Assert.That(test.Shell.Entries, Is.EqualTo((object[])[tabs[0], tabs[1]]));
    }

    /// <summary>
    /// Restoring an Undo item whose time has passed, as a click in the moment it goes can, does nothing.
    /// </summary>
    [Test]
    public void RestoringAnExpiredUndoItemDoesNothing() {
        TestShell test = ShellWithTabs(2);
        List<ITabViewModel> tabs = Tabs(test.Shell);
        test.Shell.CloseTabCommand.Execute(tabs[0]);
        var closedTab = (IClosedTabViewModel)test.Shell.Entries[0];
        test.Clock.Advance(_undoItemLifetime);
        Assert.That(() => test.Shell.RestoreTabCommand.Execute(closedTab), Throws.Nothing);
        Assert.That(test.Shell.Entries, Is.EqualTo((object[])[tabs[1]]));
        Assert.That(test.Shell.SelectedTab, Is.SameAs(tabs[1]));
    }

    /// <summary>
    /// Closing or moving a tab that is no longer among the entries does nothing.
    /// </summary>
    [Test]
    public void ClosingOrMovingATabThatIsGoneDoesNothing() {
        TestShell test = ShellWithTabs(2);
        List<ITabViewModel> tabs = Tabs(test.Shell);
        test.Shell.CloseTabCommand.Execute(tabs[0]);
        var closedTab = (IClosedTabViewModel)test.Shell.Entries[0];
        Assert.That(() => test.Shell.CloseTabCommand.Execute(tabs[0]), Throws.Nothing);
        Assert.That(() => test.Shell.MoveTab(tabs[0], 1), Throws.Nothing);
        Assert.That(test.Shell.Entries, Is.EqualTo((object[])[closedTab, tabs[1]]));
        Assert.That(test.Shell.SelectedTab, Is.SameAs(tabs[1]));
    }

    /// <summary>
    /// A New Tab page that a chosen page replaced and the page of a tab whose Undo item went stop listening to the
    /// texts, and a closed tab keeps listening while its Undo item is there.
    /// </summary>
    [Test]
    public void PagesTheShellDropsStopListeningToTheTexts() {
        ListenerCountingTexts texts = new();
        var test = TestShell.Create(texts, ShellTestData.Version, BuildKind.Desktop);
        int listenersAtStart = texts.ListenerCount;
        Choose(test.Shell.SelectedTab, AppPage.SpawnEditor);
        Assert.That(texts.ListenerCount, Is.EqualTo(listenersAtStart));
        test.Shell.NewTabCommand.Execute(null);
        test.Shell.CloseSelectedTabCommand.Execute(null);
        Assert.That(texts.ListenerCount, Is.EqualTo(listenersAtStart + 1));
        test.Clock.Advance(_undoItemLifetime);
        Assert.That(texts.ListenerCount, Is.EqualTo(listenersAtStart));
    }

    /// <summary>
    /// A tab restored from its Undo item still reports the change of its title when the language changes, also after
    /// the time of its Undo item has passed.
    /// </summary>
    [Test]
    public void RestoredTabStillFollowsTheLanguage() {
        SetupSettings settings = new();
        var test = TestShell.Create(ShellTestData.WithGerman(settings), ShellTestData.Version, BuildKind.Desktop);
        test.Shell.NewTabCommand.Execute(null);
        List<ITabViewModel> tabs = Tabs(test.Shell);
        test.Shell.CloseTabCommand.Execute(tabs[0]);
        test.Shell.RestoreTabCommand.Execute((IClosedTabViewModel)test.Shell.Entries[0]);
        test.Clock.Advance(_undoItemLifetime);
        List<string?> changes = [];
        tabs[0].PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        settings.Language = ShellTestData.German;
        Assert.That(tabs[0].Title, Is.EqualTo("Neuer Tab"));
        Assert.That(changes, Does.Contain(nameof(ITabViewModel.Title)));
    }

    /// <summary>
    /// The gear adds a Settings tab after the last entry once, and then selects the first tab that shows Settings,
    /// however it came to show it.
    /// </summary>
    [Test]
    public void OpenSettingsAddsOneSettingsTabAndThenSelectsTheFirst() {
        ShellViewModel shell = ShellWithTabs(1).Shell;
        ITabViewModel first = shell.SelectedTab;
        shell.OpenSettingsCommand.Execute(null);
        ITabViewModel settings = shell.SelectedTab;
        Assert.That(shell.Entries, Is.EqualTo((object[])[first, settings]));
        Assert.That(settings.Page.AppPage, Is.EqualTo(AppPage.Settings));
        shell.SelectedTab = first;
        shell.OpenSettingsCommand.Execute(null);
        Assert.That(shell.SelectedTab, Is.SameAs(settings));
        Assert.That(shell.Entries, Has.Count.EqualTo(2));
        Choose(first, AppPage.Settings);
        shell.OpenSettingsCommand.Execute(null);
        Assert.That(shell.SelectedTab, Is.SameAs(first));
        Assert.That(shell.Entries, Has.Count.EqualTo(2));
    }

    /// <summary>
    /// Next and previous skip Undo items and wrap around at the two ends.
    /// </summary>
    [Test]
    public void NextAndPreviousWrapAround() {
        ShellViewModel shell = ShellWithTabs(4).Shell;
        List<ITabViewModel> tabs = Tabs(shell);
        shell.CloseTabCommand.Execute(tabs[1]);
        shell.SelectNextTabCommand.Execute(null);
        Assert.That(shell.SelectedTab, Is.SameAs(tabs[0]));
        shell.SelectNextTabCommand.Execute(null);
        Assert.That(shell.SelectedTab, Is.SameAs(tabs[2]));
        shell.SelectPreviousTabCommand.Execute(null);
        shell.SelectPreviousTabCommand.Execute(null);
        Assert.That(shell.SelectedTab, Is.SameAs(tabs[3]));
    }

    /// <summary>
    /// A number counts the tabs only, skipping Undo items, and does nothing past the last tab.
    /// </summary>
    [Test]
    public void NumberCountsTabsOnly() {
        ShellViewModel shell = ShellWithTabs(3).Shell;
        List<ITabViewModel> tabs = Tabs(shell);
        shell.CloseTabCommand.Execute(tabs[0]);
        shell.SelectTabByNumberCommand.Execute(1);
        Assert.That(shell.SelectedTab, Is.SameAs(tabs[1]));
        shell.SelectTabByNumberCommand.Execute(2);
        Assert.That(shell.SelectedTab, Is.SameAs(tabs[2]));
        shell.SelectTabByNumberCommand.Execute(1);
        shell.SelectTabByNumberCommand.Execute(3);
        shell.SelectTabByNumberCommand.Execute(9);
        Assert.That(shell.SelectedTab, Is.SameAs(tabs[1]));
    }

    /// <summary>
    /// A page chosen on the New Tab page replaces the tab's page in the same tab, and adds no history entry.
    /// </summary>
    [Test]
    public void ChosenPageReplacesThePageWithoutHistory() {
        ShellViewModel shell = ShellWithTabs(1).Shell;
        ITabViewModel tab = shell.SelectedTab;
        Choose(tab, AppPage.RandomizerGenerate);
        Assert.That(shell.Entries, Is.EqualTo((object[])[tab]));
        Assert.That(tab.Page, Is.InstanceOf<ITitlePageViewModel>());
        Assert.That(tab.Page.AppPage, Is.EqualTo(AppPage.RandomizerGenerate));
        Assert.That(tab.Page.History.HasMoreThanOneEntry, Is.False);
    }

    /// <summary>
    /// The version text ends before the first plus sign, or is the whole version when it has none.
    /// </summary>
    [TestCase("1.2.3-test+0123abcd", "1.2.3-test")]
    [TestCase("1.2.3-test+0123abcd+more", "1.2.3-test")]
    [TestCase("1.2.3-test", "1.2.3-test")]
    public void VersionTextEndsBeforeThePlusSign(string version, string expected) =>
        Assert.That(TestShell.Create(ShellTestData.English(), version, BuildKind.Desktop).Shell.VersionText,
            Is.EqualTo(expected));

    /// <summary>
    /// The word for the kind of build follows the kind the shell was handed.
    /// </summary>
    [TestCase(BuildKind.Desktop, "Desktop")]
    [TestCase(BuildKind.Browser, "Browser")]
    public void BuildKindTextFollowsTheKind(BuildKind buildKind, string expected) =>
        Assert.That(TestShell.Create(ShellTestData.English(), ShellTestData.Version, buildKind).Shell.BuildKindText,
            Is.EqualTo(expected));

    /// <summary>
    /// The word for the kind of build follows the language and reports its change.
    /// </summary>
    [Test]
    public void BuildKindTextFollowsTheLanguage() {
        SetupSettings settings = new();
        ShellViewModel shell =
            TestShell.Create(ShellTestData.WithGerman(settings), ShellTestData.Version, BuildKind.Desktop).Shell;
        List<string?> changes = [];
        shell.PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        settings.Language = ShellTestData.German;
        Assert.That(shell.BuildKindText, Is.EqualTo("Arbeitsplatz"));
        Assert.That(changes, Does.Contain(nameof(ShellViewModel.BuildKindText)));
    }

    /// <summary>
    /// The app's own texts in English, counting the handlers that listen to their change of language.
    /// </summary>
    private sealed class ListenerCountingTexts : ILocalizedTexts {
        /// <summary>
        /// The texts that the lookups and the handlers go to.
        /// </summary>
        private readonly ILocalizedTexts _texts = ShellTestData.English();

        /// <inheritdoc/>
        public event EventHandler? LanguageChanged {
            add {
                _texts.LanguageChanged += value;
                ListenerCount++;
            }
            remove {
                _texts.LanguageChanged -= value;
                ListenerCount--;
            }
        }

        /// <summary>
        /// The number of handlers that listen to the change of language now.
        /// </summary>
        public int ListenerCount { get; private set; }

        /// <inheritdoc/>
        public string this[string key] => _texts[key];
    }
}