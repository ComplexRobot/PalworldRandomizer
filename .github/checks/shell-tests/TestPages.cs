using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Changes the pages of a shell's tabs for the tests, the way the New Tab page does.
/// </summary>
public static class TestPages {
    /// <summary>
    /// Chooses <paramref name="appPage"/> on the New Tab page of <paramref name="tab"/>, which puts that page into the
    /// tab.
    /// </summary>
    public static void Choose(ITabViewModel tab, AppPage appPage) {
        var newTabPage = (INewTabPageViewModel)tab.Page;
        newTabPage.ChoosePageCommand.Execute(newTabPage.MatchingPages.Single(choice => choice.AppPage == appPage));
    }
}