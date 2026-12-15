using System.Globalization;
using FluentIcons.Common;
using NUnit.Framework;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Plain tests of the New Tab page and its search.
/// </summary>
public sealed class NewTabPageViewModelTests {
    /// <summary>
    /// The names of the pages whose choices the page offers, in their order.
    /// </summary>
    private static List<string> Names(NewTabPageViewModel page) =>
        [.. page.MatchingPages.Select(choice => choice.Name)];

    /// <summary>
    /// The page offers the four pages of the app in their order, each with its name, description and symbol.
    /// </summary>
    [Test]
    public void OffersTheFourPagesInOrder() {
        NewTabPageViewModel page = new(ShellTestData.English());
        Assert.That(page.MatchingPages.Select(choice => choice.AppPage), Is.EqualTo(AppPage.All));
        Assert.That(Names(page), Is.EqualTo((List<string>)["Pal Spawn Randomizer Settings",
            "Pal Spawn Randomizer Generate", "Pal Spawn Editor", "Settings"]));
        Assert.That(page.MatchingPages.Select(choice => choice.Description), Is.EqualTo((List<string>)[
            "Choose areas and configure a randomization template.",
            "Order templates, resolve overlaps and generate PalSchema files.",
            "Inspect and edit spawn tables as YAML or JSON.",
            "Set up game files, language, appearance and the text editor."]));
        Assert.That(page.MatchingPages.Select(choice => choice.Symbol),
            Is.EqualTo((List<Symbol>)[Symbol.Options, Symbol.ArrowShuffle, Symbol.Code, Symbol.Settings]));
    }

    /// <summary>
    /// The New Tab page is named New Tab, has the grid symbol and shows no page of the app.
    /// </summary>
    [Test]
    public void HasItsNameAndTheGridSymbol() {
        NewTabPageViewModel page = new(ShellTestData.English());
        Assert.That(page.Title, Is.EqualTo("New Tab"));
        Assert.That(page.Symbol, Is.EqualTo(Symbol.Grid));
        Assert.That(page.AppPage, Is.Null);
    }

    /// <summary>
    /// The search keeps the pages whose name holds the text, ignoring case, and an empty search keeps all four.
    /// </summary>
    [Test]
    public void SearchKeepsThePagesWhoseNameHoldsTheText() {
        NewTabPageViewModel page = new(ShellTestData.English()) { SearchText = "rANDOMIZER" };
        Assert.That(Names(page), Is.EqualTo((List<string>)["Pal Spawn Randomizer Settings",
            "Pal Spawn Randomizer Generate"]));
        page.SearchText = "settings";
        Assert.That(Names(page), Is.EqualTo((List<string>)["Pal Spawn Randomizer Settings", "Settings"]));
        Assert.That(page.NoPageMatches, Is.False);
        page.SearchText = "";
        Assert.That(page.MatchingPages, Has.Count.EqualTo(AppPage.All.Count));
    }

    /// <summary>
    /// The search ignores case the same way under every system culture, so that a capital I still matches a small i
    /// under the Turkish culture, whose rules pair the capital I with the dotless i.
    /// </summary>
    [Test]
    public void SearchIgnoresCaseUnderTheTurkishCulture() {
        CultureInfo systemCulture = CultureInfo.CurrentCulture;
        CultureInfo.CurrentCulture = new("tr-TR");

        try {
            NewTabPageViewModel page = new(ShellTestData.English()) { SearchText = "EDITOR" };
            Assert.That(Names(page), Is.EqualTo((List<string>)["Pal Spawn Editor"]));
        } finally {
            CultureInfo.CurrentCulture = systemCulture;
        }
    }

    /// <summary>
    /// A search that no name holds keeps no page and tells so.
    /// </summary>
    [Test]
    public void SearchWithNoMatchTellsSo() {
        NewTabPageViewModel page = new(ShellTestData.English());
        List<string?> changes = [];
        page.PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        page.SearchText = "no such page";
        Assert.That(page.MatchingPages, Is.Empty);
        Assert.That(page.NoPageMatches, Is.True);
        Assert.That(changes, Does.Contain(nameof(NewTabPageViewModel.MatchingPages)));
        Assert.That(changes, Does.Contain(nameof(NewTabPageViewModel.NoPageMatches)));
    }

    /// <summary>
    /// A change of language filters the pages again by their names in the new language.
    /// </summary>
    [Test]
    public void SearchFiltersAgainAfterAChangeOfLanguage() {
        SetupSettings settings = new();
        NewTabPageViewModel page = new(ShellTestData.WithGerman(settings)) { SearchText = "einstellung" };
        Assert.That(page.NoPageMatches, Is.True);
        List<string?> changes = [];
        page.PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        settings.Language = ShellTestData.German;
        Assert.That(Names(page), Is.EqualTo((List<string>)["Einstellungen"]));
        Assert.That(page.NoPageMatches, Is.False);
        Assert.That(page.Title, Is.EqualTo("Neuer Tab"));
        Assert.That(changes, Does.Contain(nameof(NewTabPageViewModel.MatchingPages)));
        Assert.That(changes, Does.Contain(nameof(NewTabPageViewModel.Title)));
    }

    /// <summary>
    /// Choosing a page announces the choice.
    /// </summary>
    [Test]
    public void ChoosingAPageAnnouncesIt() {
        NewTabPageViewModel page = new(ShellTestData.English());
        List<PageChoice> chosen = [];
        page.PageChosen += (_, choice) => chosen.Add(choice);
        page.ChoosePageCommand.Execute(page.MatchingPages[2]);
        Assert.That(chosen.Select(choice => choice.AppPage), Is.EqualTo((List<AppPage>)[AppPage.SpawnEditor]));
    }
}