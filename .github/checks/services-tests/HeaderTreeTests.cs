using NUnit.Framework;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Elements.Tree;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ViewModels;

namespace ServicesTests;

/// <summary>
/// Tests of the header of the window's tree, read with no UI: what it shows for a new shell, the change it announces
/// for another language and the commands that its input reaches.
/// </summary>
public sealed class HeaderTreeTests {
    /// <summary>
    /// The code of German.
    /// </summary>
    private const string _german = "de";

    /// <summary>
    /// The texts of the header in a made-up German.
    /// </summary>
    private const string _germanTexts = "TabListName: Offene Tabs\nLanguageButtonName: Sprache\n"
        + "SettingsPageName: Einstellungen\nUndoClosedTab: Zurück\nCloseTabButtonName: Tab zu\n"
        + "NewTabButtonName: Neuer Tab\n";

    /// <summary>
    /// The character of each symbol, as the header gets them.
    /// </summary>
    private static readonly SymbolCharacters _characters = new();

    /// <summary>
    /// A new shell shows its New Tab page's tab and the plus, the app icon before them, and the flag of English, a
    /// chevron and the gear at the right end.
    /// </summary>
    [Test]
    public void ANewShellShowsItsTabThePlusAndTheButtons() {
        TestHeader header = new();
        Assert.That(EntryContents(header.Tree.Strip),
            Is.EqualTo((List<string>)[$"[[{_characters.Grid} New Tab] ({_characters.Dismiss})]", _characters.Add]));
        Assert.That(Describe(header.Tree.Strip.Leading), Is.EqualTo("icon.ico"));
        Assert.That(Describe(header.Tree.Strip.Trailing),
            Is.EqualTo($"[([Flags/US.png {_characters.ChevronDown}]) ({_characters.Settings})]"));
    }

    /// <summary>
    /// The language list starts closed and holds a row per language, with the check mark only on English.
    /// </summary>
    [Test]
    public void TheLanguageListMarksEnglish() {
        PopUpListElement list = new TestHeader().Tree.LanguageButton.PopUp!;
        Assert.That(list.IsShown, Is.False);
        Assert.That(list.Items, Has.Count.EqualTo(new LanguageList().Read().Count));
        Assert.That(list.Items.Take(2).Select(Describe), Is.EqualTo((List<string>)[
            $"[{_characters.Checkmark} Flags/US.png English]",
            "[Flags/ES.png Español (España)]",
        ]));
    }

    /// <summary>
    /// The language list lines up with the right edge of the language button.
    /// </summary>
    [Test]
    public void TheLanguageListLinesUpWithTheRightEdge() =>
        Assert.That(new TestHeader().Tree.LanguageButton.PopUp!.Alignment, Is.EqualTo(PopUpAlignment.Right));

    /// <summary>
    /// Another language puts its flag on the language button, announced once by the flag, and moves the check mark.
    /// </summary>
    [Test]
    public void AnotherLanguageIsAnnouncedByTheFlag() {
        TestHeader header = new();
        var flag = (PictureElement)((ContainerElement)header.Tree.LanguageButton.Content).Children[0];
        List<object?> senders = [];
        flag.Changed += (sender, _) => senders.Add(sender);
        header.Settings.Language = _german;
        Assert.That(flag.Name, Is.EqualTo("Flags/DE.png"));
        Assert.That(senders, Is.EqualTo((List<object?>)[flag]));
        Assert.That(header.Tree.LanguageButton.PopUp!.Items.Select(Describe)
                .Where(item => item.Contains(_characters.Checkmark, StringComparison.Ordinal)),
            Is.EqualTo((List<string>)[$"[{_characters.Checkmark} Flags/DE.png Deutsch]"]));
    }

    /// <summary>
    /// Activating the language button opens its list, and a pick there closes it and chooses the language picked.
    /// </summary>
    [Test]
    public void APickInTheLanguageListChoosesItsLanguage() {
        TestHeader header = new();
        int germanIndex = header.Shell.LanguageSelector.Rows.Select(row => row.Choice.Code).ToList().IndexOf(_german);
        PopUpListElement list = header.Tree.LanguageButton.PopUp!;
        header.Tree.LanguageButton.Activate();
        Assert.That(list.IsShown, Is.True);
        list.Pick(germanIndex);
        Assert.That(list.IsShown, Is.False);
        Assert.That(header.Settings.Language, Is.EqualTo(_german));
    }

    /// <summary>
    /// Activating the gear selects a tab with the Settings page.
    /// </summary>
    [Test]
    public void TheSettingsButtonOpensTheSettingsPage() {
        TestHeader header = new();
        header.Tree.SettingsButton.Activate();
        Assert.That(header.Shell.SelectedTab.Page.AppPage, Is.EqualTo(AppPage.Settings));
    }

    /// <summary>
    /// A tab's close button activates on a press, and activating it leaves its Undo item, followed by the new tab that
    /// takes its place.
    /// </summary>
    [Test]
    public void TheCloseButtonLeavesTheUndoItem() {
        TestHeader header = new();
        StripElement strip = header.Tree.Strip;
        ButtonElement closeButton = CloseButtonOf(strip.ContentOf(strip.Strip.Entries[0]));
        Assert.That(closeButton.ActivatesOnPress, Is.True);
        closeButton.Activate();
        Assert.That(EntryContents(strip), Is.EqualTo((List<string>)[
            $"[{_characters.ArrowUndo} Undo]",
            $"[[{_characters.Grid} New Tab] ({_characters.Dismiss})]",
            _characters.Add,
        ]));
    }

    /// <summary>
    /// A tab closed and brought back by its Undo item is followed by the content of its new entry, and no longer by
    /// the content its entry had before the close.
    /// </summary>
    [Test]
    public void ATabBroughtBackByUndoIsFollowedOnlyByItsNewContent() {
        TestHeader header = new();
        StripElement strip = header.Tree.Strip;
        ITabViewModel tab = header.Shell.SelectedTab;
        TextElement earlierTitle = TitleOf(strip.ContentOf(strip.Strip.Entries[0]));
        int earlierTitleChanges = 0;
        earlierTitle.Changed += (_, _) => earlierTitleChanges++;
        header.Shell.CloseTabCommand.Execute(tab);
        header.Shell.RestoreTabCommand.Execute(header.Shell.Entries.OfType<IClosedTabViewModel>().Single());
        var page = (INewTabPageViewModel)tab.Page;
        page.ChoosePageCommand.Execute(page.MatchingPages[0]);
        Assert.That(earlierTitleChanges, Is.Zero);
        Assert.That(TitleOf(strip.ContentOf(strip.Strip.Entries.Single(entry => entry.Tab == tab))).Text,
            Is.EqualTo(tab.Title));
    }

    /// <summary>
    /// The tab in the content of a tab's entry holds the symbol and the title and no button, and an Undo item and the
    /// plus have the role of a button.
    /// </summary>
    [Test]
    public void TheEntriesHaveTheRolesOfATabAndOfButtons() {
        TestHeader header = new();
        StripElement strip = header.Tree.Strip;
        ContainerElement tab = TabOf(strip.ContentOf(strip.Strip.Entries[0]));
        Assert.That(tab.Role, Is.EqualTo(ElementRole.Tab));
        Assert.That(tab.Children.OfType<ButtonElement>(), Is.Empty);
        header.Shell.CloseTabCommand.Execute(header.Shell.SelectedTab);
        Assert.That(strip.Strip.Entries.Select(entry => strip.ContentOf(entry).Role),
            Is.EqualTo((List<ElementRole>)[ElementRole.StripButton, ElementRole.Plain, ElementRole.StripButton]));
    }

    /// <summary>
    /// The list of tabs, each button that shows only a symbol or a picture, and the Undo item have a name in the
    /// selected language, which follows another language on the same elements.
    /// </summary>
    [Test]
    public void TheNamesFollowTheLanguage() {
        TestHeader header = new();
        header.Shell.CloseTabCommand.Execute(header.Shell.SelectedTab);
        StripElement strip = header.Tree.Strip;
        List<Element> contents = [.. strip.Strip.Entries.Select(strip.ContentOf)];
        var undoText = (TextElement)((ContainerElement)contents[0]).Children[1];
        List<Element> named = [
            strip, CloseButtonOf(contents[1]), contents[2], header.Tree.LanguageButton, header.Tree.SettingsButton,
        ];
        Assert.That(named.Select(static element => element.AccessibleName),
            Is.EqualTo((List<string>)["Open tabs", "Close tab", "New tab", "Language", "Settings"]));
        Assert.That(undoText.Text, Is.EqualTo("Undo"));
        header.Settings.Language = _german;
        Assert.That(named.Select(static element => element.AccessibleName),
            Is.EqualTo((List<string>)["Offene Tabs", "Tab zu", "Neuer Tab", "Sprache", "Einstellungen"]));
        Assert.That(undoText.Text, Is.EqualTo("Zurück"));
        Assert.That(strip.Strip.Entries.Select(strip.ContentOf), Is.EqualTo(contents));
    }

    /// <summary>
    /// The tab in the content of a tab's entry.
    /// </summary>
    private static ContainerElement TabOf(Element tabContent) =>
        (ContainerElement)((ContainerElement)tabContent).Children[0];

    /// <summary>
    /// The close button beside the tab in the content of a tab's entry.
    /// </summary>
    private static ButtonElement CloseButtonOf(Element tabContent) =>
        (ButtonElement)((ContainerElement)tabContent).Children[1];

    /// <summary>
    /// The title in the content of a tab's entry.
    /// </summary>
    private static TextElement TitleOf(Element tabContent) => (TextElement)TabOf(tabContent).Children[1];

    /// <summary>
    /// The content of each entry of <paramref name="strip"/> in the strip's order, as <see cref="Describe"/> writes
    /// it.
    /// </summary>
    private static List<string> EntryContents(StripElement strip) =>
        [.. strip.Strip.Entries.Select(strip.ContentOf).Select(Describe)];

    /// <summary>
    /// <paramref name="element"/> as text: a container's shown children in brackets, a button's content in
    /// parentheses, and the text, the symbol's character or the picture's name of the other elements.
    /// </summary>
    private static string Describe(Element element) => element switch {
        ContainerElement container =>
            $"[{string.Join(" ", container.Children.Where(child => child.IsShown).Select(Describe))}]",
        ButtonElement button => $"({Describe(button.Content)})",
        TextElement text => text.Text,
        SymbolElement symbol => symbol.Character,
        PictureElement picture => picture.Name,
        _ => throw new ArgumentOutOfRangeException(nameof(element), element, null),
    };

    /// <summary>
    /// A shell in the app's own texts and the made-up German on settings of its own, and its header.
    /// </summary>
    private sealed class TestHeader {
        /// <summary>
        /// The version that the shell shows.
        /// </summary>
        private const string _version = "1.2.3-test";

        /// <summary>
        /// Builds the shell, with a language selector of the app's languages on <see cref="Settings"/>, and its
        /// header.
        /// </summary>
        public TestHeader() {
            LocalizedTexts texts = new(new Texts(Settings,
                LocaleFiles.Read().Append(new(_german, _germanTexts)).ToDictionary()));
            Shell = new(texts, new LanguageSelectorViewModel(Settings, new LanguageList()), TimeProvider.System,
                _version, BuildKind.Desktop);
            Tree = new(Shell, texts, _characters);
        }

        /// <summary>
        /// The settings that hold the selected language.
        /// </summary>
        public SetupSettings Settings { get; } = new();

        /// <summary>
        /// The shell.
        /// </summary>
        public ShellViewModel Shell { get; }

        /// <summary>
        /// The header of the shell.
        /// </summary>
        public HeaderTree Tree { get; }
    }
}