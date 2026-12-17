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
/// Tests of the elements of the New Tab page and the title page, read without a UI.
/// </summary>
public sealed class PageTreeTests {
    /// <summary>
    /// The code of the made-up German.
    /// </summary>
    private const string _german = "de";

    /// <summary>
    /// The texts that the made-up German has. Every other key falls back to English.
    /// </summary>
    private const string _germanTexts = "SettingsPageName: Einstellungen\nSearchPagesHint: Seiten suchen\n";

    /// <summary>
    /// The New Tab page shows a scrolling column with the empty search box and its hint, a large button per page of
    /// the app with the page's symbol, name and description, and the hidden text for a search with no match.
    /// </summary>
    [Test]
    public void NewTabPageShowsTheSearchBoxAndAButtonPerPage() {
        ILocalizedTexts texts = TestTexts(new());
        Element element = ElementOf(new NewTabPageViewModel(texts), texts);
        Assert.That(((ContainerElement)element).Scrolls, Is.True);
        Assert.That(Column(element).Role, Is.EqualTo(ElementRole.PageColumn));
        Assert.That(SearchBox(element).Text, Is.Empty);
        Assert.That(SearchBox(element).Placeholder, Is.EqualTo("Search pages"));
        Assert.That(PageButtons(element).Children.Select(button => button.Role),
            Is.All.EqualTo(ElementRole.LargeButton));
        Assert.That(PageButtons(element).Children.Select(button => ButtonTexts(button)[1]), Is.EqualTo((List<string>)[
            "Pal Spawn Randomizer Settings", "Pal Spawn Randomizer Generate", "Pal Spawn Editor", "Settings"]));
        Assert.That(ButtonTexts(PageButtons(element).Children[0]), Is.EqualTo((List<string>)[
            "\uF587", "Pal Spawn Randomizer Settings", "Choose areas and configure a randomization template."]));
        Assert.That(NoMatchText(element).Text, Is.EqualTo("No page matches the search."));
        Assert.That(NoMatchText(element).IsShown, Is.False);
    }

    /// <summary>
    /// An edit of the search box reaches the page's search, and a search with no match takes the buttons away in one
    /// announcement and shows the text that says so.
    /// </summary>
    [Test]
    public void AnEditWithNoMatchTakesTheButtonsAway() {
        ILocalizedTexts texts = TestTexts(new());
        NewTabPageViewModel page = new(texts);
        Element element = ElementOf(page, texts);
        List<object?> senders = [];
        PageButtons(element).Changed += (sender, _) => senders.Add(sender);
        SearchBox(element).Edit("no such page");
        Assert.That(page.SearchText, Is.EqualTo("no such page"));
        Assert.That(PageButtons(element).Children, Is.Empty);
        Assert.That(senders, Is.EqualTo((List<object?>)[PageButtons(element)]));
        Assert.That(NoMatchText(element).IsShown, Is.True);
    }

    /// <summary>
    /// Activating the button of a page chooses that page.
    /// </summary>
    [Test]
    public void ActivatingAButtonChoosesItsPage() {
        ILocalizedTexts texts = TestTexts(new());
        NewTabPageViewModel page = new(texts);
        List<AppPage> chosen = [];
        page.PageChosen += (_, choice) => chosen.Add(choice.AppPage);
        ((ButtonElement)PageButtons(ElementOf(page, texts)).Children[1]).Activate();
        Assert.That(chosen, Is.EqualTo((List<AppPage>)[AppPage.RandomizerGenerate]));
    }

    /// <summary>
    /// The hint of the search box and the names on the buttons follow the language.
    /// </summary>
    [Test]
    public void NewTabPageFollowsTheLanguage() {
        SetupSettings settings = new();
        ILocalizedTexts texts = TestTexts(settings);
        Element element = ElementOf(new NewTabPageViewModel(texts), texts);
        settings.Language = _german;
        Assert.That(SearchBox(element).Placeholder, Is.EqualTo("Seiten suchen"));
        Assert.That(ButtonTexts(PageButtons(element).Children[3])[1], Is.EqualTo("Einstellungen"));
    }

    /// <summary>
    /// The title page shows its title as a page title, and a change of language changes the title in one
    /// announcement.
    /// </summary>
    [Test]
    public void TitlePageFollowsTheLanguage() {
        SetupSettings settings = new();
        ILocalizedTexts texts = TestTexts(settings);
        var title = (TextElement)ElementOf(new TitlePageViewModel(texts, AppPage.Settings), texts);
        List<object?> senders = [];
        title.Changed += (sender, _) => senders.Add(sender);
        Assert.That(title.Role, Is.EqualTo(ElementRole.PageTitle));
        Assert.That(title.Text, Is.EqualTo("Settings"));
        settings.Language = _german;
        Assert.That(title.Text, Is.EqualTo("Einstellungen"));
        Assert.That(senders, Is.EqualTo((List<object?>)[title]));
    }

    /// <summary>
    /// The app's own texts and the made-up German, following the language of <paramref name="settings"/>.
    /// </summary>
    private static LocalizedTexts TestTexts(SetupSettings settings) =>
        new(new Texts(settings, LocaleFiles.Read().Append(new(_german, _germanTexts)).ToDictionary()));

    /// <summary>
    /// The element of <paramref name="page"/>, with its texts from <paramref name="texts"/>.
    /// </summary>
    private static Element ElementOf(IPageViewModel page, ILocalizedTexts texts) =>
        new PageTree(texts, new SymbolCharacters()).ElementOf(page);

    /// <summary>
    /// The column of the New Tab page's <paramref name="element"/>, the only child of its scrolling container.
    /// </summary>
    private static ContainerElement Column(Element element) =>
        (ContainerElement)((ContainerElement)element).Children[0];

    /// <summary>
    /// The search box of the New Tab page's <paramref name="element"/>, first in its column.
    /// </summary>
    private static TextBoxElement SearchBox(Element element) => (TextBoxElement)Column(element).Children[0];

    /// <summary>
    /// The layers of the New Tab page's <paramref name="element"/> that hold the buttons and the text for a search
    /// with no match, second in its column.
    /// </summary>
    private static ContainerElement Results(Element element) => (ContainerElement)Column(element).Children[1];

    /// <summary>
    /// The container of the page buttons of the New Tab page's <paramref name="element"/>.
    /// </summary>
    private static ContainerElement PageButtons(Element element) => (ContainerElement)Results(element).Children[0];

    /// <summary>
    /// The text for a search with no match of the New Tab page's <paramref name="element"/>.
    /// </summary>
    private static TextElement NoMatchText(Element element) => (TextElement)Results(element).Children[1];

    /// <summary>
    /// The symbol character, the name and the description that the page button <paramref name="button"/> shows.
    /// </summary>
    private static List<string> ButtonTexts(Element button) {
        var content = (ContainerElement)((ButtonElement)button).Content;
        var lines = (ContainerElement)content.Children[1];
        return [
            ((SymbolElement)content.Children[0]).Character,
            .. lines.Children.Select(line => ((TextElement)line).Text),
        ];
    }
}