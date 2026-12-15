using NUnit.Framework;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Plain tests of what every page has besides its title and symbol.
/// </summary>
public sealed class PageViewModelTests {
    /// <summary>
    /// The first entry of a page's history shows the page's name in the current language, also when a later entry
    /// puts it behind the current one.
    /// </summary>
    [Test]
    public void FirstHistoryEntryFollowsTheLanguage() {
        SetupSettings settings = new();
        TitlePageViewModel page = new(ShellTestData.WithGerman(settings), AppPage.Settings);
        page.History.Add(new("Subpage"));
        settings.Language = ShellTestData.German;
        Assert.That(page.History.EntriesBehind.Select(entry => entry.Text),
            Is.EqualTo((List<string>)["Einstellungen"]));
    }
}