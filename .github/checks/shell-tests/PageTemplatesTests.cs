using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Headless tests of the data templates in <c>App.axaml</c> that pick the view of each kind of page.
/// </summary>
public sealed class PageTemplatesTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double WindowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double WindowHeight = 600;

    /// <summary>
    /// A New Tab page shown in a content control gets the New Tab page's view.
    /// </summary>
    [AvaloniaTest]
    public void NewTabPageGetsItsView() {
        IPageViewModel page = TestShell.Create(ShellTestData.English(), ShellTestData.Version, BuildKind.Desktop)
            .Shell.SelectedTab.Page;
        Assert.That(page, Is.InstanceOf<INewTabPageViewModel>());
        Assert.That(Show(page).OfType<NewTabPageView>().Single().DataContext, Is.SameAs(page));
    }

    /// <summary>
    /// A title page shown in a content control gets the title page's view, which shows the page's title.
    /// </summary>
    [AvaloniaTest]
    public void TitlePageGetsItsViewWithItsTitle() {
        TitlePageViewModel page = new(ShellTestData.English(), AppPage.SpawnEditor);
        TitlePageView view = Show(page).OfType<TitlePageView>().Single();
        Assert.That(view.DataContext, Is.SameAs(page));
        Assert.That(view.FindControl<TextBlock>("PageTitle")!.Text, Is.EqualTo(page.Title));
    }

    /// <summary>
    /// Shows <paramref name="page"/> as the content of a content control in a test window and returns what the control
    /// draws.
    /// </summary>
    private static List<Visual> Show(IPageViewModel page) {
        ContentControl host = new() { Content = page };
        TestInput.Settle(TestWindows.Show(host, WindowWidth, WindowHeight));
        return [.. host.GetVisualDescendants()];
    }
}