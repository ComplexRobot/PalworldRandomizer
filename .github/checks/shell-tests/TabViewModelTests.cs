using FluentIcons.Common;
using NUnit.Framework;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Plain tests of a tab's title and symbol.
/// </summary>
public sealed class TabViewModelTests {
    /// <summary>
    /// A tab with the New Tab page has its name and the grid symbol, and a chosen page brings its own title and
    /// symbol, with a change notice for each.
    /// </summary>
    [Test]
    public void TitleAndSymbolFollowThePage() {
        ITabViewModel tab = TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop)
            .Shell.SelectedTab;
        Assert.That(tab.Title, Is.EqualTo("New Tab"));
        Assert.That(tab.Symbol, Is.EqualTo(Symbol.Grid));
        List<string?> changes = [];
        tab.PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        var page = (INewTabPageViewModel)tab.Page;
        page.ChoosePageCommand.Execute(page.MatchingPages[1]);
        Assert.That(tab.Title, Is.EqualTo("Pal Spawn Randomizer Generate"));
        Assert.That(tab.Symbol, Is.EqualTo(Symbol.ArrowShuffle));
        Assert.That(changes, Is.SupersetOf((List<string>)[nameof(ITabViewModel.Page), nameof(ITabViewModel.Title),
            nameof(ITabViewModel.Symbol)]));
    }

    /// <summary>
    /// A tab's title follows the language and reports its change.
    /// </summary>
    [Test]
    public void TitleFollowsTheLanguage() {
        SetupSettings settings = new();
        ITabViewModel tab = TestShell.Create(ShellTestData.WithGerman(settings), ShellTestData.Version,
            BuildKind.Desktop).Shell.SelectedTab;
        List<string?> changes = [];
        tab.PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        settings.Language = ShellTestData.German;
        Assert.That(tab.Title, Is.EqualTo("Neuer Tab"));
        Assert.That(changes, Does.Contain(nameof(ITabViewModel.Title)));
    }
}