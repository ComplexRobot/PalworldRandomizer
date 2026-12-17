using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Headless tests of the drawn title row in the drawn window's tree of a test shell.
/// </summary>
public sealed class TitleRowTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double _windowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double _windowHeight = 400;

    /// <summary>
    /// The key of the word for each kind of build.
    /// </summary>
    private readonly Dictionary<BuildKind, string> _buildKindKeys = new() {
        [BuildKind.Desktop] = "DesktopBuild",
        [BuildKind.Browser] = "BrowserBuild"
    };

    /// <summary>
    /// The texts the shell of each test uses.
    /// </summary>
    private readonly ILocalizedTexts _texts = ShellTestData.English();

    /// <summary>
    /// For each kind of build, the row shows the grid symbol, the title of the selected tab, the version the shell
    /// was handed and the word for the kind of build.
    /// </summary>
    [AvaloniaTest]
    public void ShowsTheVersionAndTheWordForEachKindOfBuild() => Enum.GetValues<BuildKind>().ToList().ForEach(kind => {
        ShownWindow shown = Show(kind);
        Assert.That(shown.Drawn<TextBlock>(shown.TitleRow.Children[0]).Text, Is.EqualTo(shown.Symbols.Grid));
        Assert.That(TextsOf(shown), Is.EqualTo((string?[])[
            _texts["NewTabPageName"], ShellTestData.Version, _texts[_buildKindKeys[kind]]]));
    });

    /// <summary>
    /// The title follows the selected tab and a change of its page.
    /// </summary>
    [AvaloniaTest]
    public void FollowsTheSelectedTab() {
        ShownWindow shown = Show(BuildKind.Desktop);
        ITabViewModel firstTab = shown.Shell.SelectedTab;
        TestPages.Choose(firstTab, AppPage.Settings);
        Assert.That(TabTitle(shown), Is.EqualTo(_texts[AppPage.Settings.NameKey]));
        shown.Shell.NewTabCommand.Execute(null);
        Assert.That(TabTitle(shown), Is.EqualTo(_texts["NewTabPageName"]));
        shown.Shell.SelectedTab = firstTab;
        Assert.That(TabTitle(shown), Is.EqualTo(_texts[AppPage.Settings.NameKey]));
    }

    /// <summary>
    /// Shows the drawn tree of a new shell in the test texts, handed <paramref name="buildKind"/>, in a test window.
    /// </summary>
    private ShownWindow Show(BuildKind buildKind) =>
        ShownWindow.Alone(TestShell.Create(_texts, ShellTestData.Version, buildKind), _windowWidth, _windowHeight);

    /// <summary>
    /// The drawn texts of the title row of <paramref name="shown"/>, once the window has settled: the selected tab's
    /// title, the version and the word for the kind of build.
    /// </summary>
    private static List<string?> TextsOf(ShownWindow shown) {
        shown.Settle();
        return [.. shown.TitleRow.Children.OfType<TextElement>().Select(text => shown.TextOf(text).Text)];
    }

    /// <summary>
    /// The drawn title of the selected tab in the title row of <paramref name="shown"/>, once the window has settled.
    /// </summary>
    private static string? TabTitle(ShownWindow shown) => TextsOf(shown)[0];
}