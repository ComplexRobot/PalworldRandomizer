using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using FluentIcons.Avalonia;
using FluentIcons.Common;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Headless tests of the title row's view alone, in a test window of the real app.
/// </summary>
public sealed class TitleRowViewTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double WindowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double WindowHeight = 100;

    /// <summary>
    /// The key of the word for each kind of build.
    /// </summary>
    private readonly Dictionary<BuildKind, string> buildKindKeys = new() {
        [BuildKind.Desktop] = "DesktopBuild",
        [BuildKind.Browser] = "BrowserBuild"
    };

    /// <summary>
    /// The texts the shell of each test uses.
    /// </summary>
    private readonly ILocalizedTexts texts = ShellTestData.English();

    /// <summary>
    /// For each kind of build, the row shows the grid symbol, the title of the selected tab, the version the shell
    /// was handed and the word for the kind of build.
    /// </summary>
    [AvaloniaTest]
    public void ShowsTheVersionAndTheWordForEachKindOfBuild() => Enum.GetValues<BuildKind>().ToList().ForEach(kind => {
        ShownRow shown = new(texts, kind);
        Assert.That(shown.View.FindControl<SymbolIcon>("TitleSymbol")!.Symbol, Is.EqualTo(Symbol.Grid));
        Assert.That(shown.TabTitle(), Is.EqualTo(texts["NewTabPageName"]));
        Assert.That(shown.View.FindControl<TextBlock>("VersionBadge")!.Text, Is.EqualTo(ShellTestData.Version));
        Assert.That(shown.View.FindControl<TextBlock>("BuildKindWord")!.Text, Is.EqualTo(texts[buildKindKeys[kind]]));
    });

    /// <summary>
    /// The title follows the selected tab and a change of its page.
    /// </summary>
    [AvaloniaTest]
    public void FollowsTheSelectedTab() {
        ShownRow shown = new(texts, BuildKind.Desktop);
        ITabViewModel firstTab = shown.Shell.SelectedTab;
        TestPages.Choose(firstTab, AppPage.Settings);
        Assert.That(shown.TabTitle(), Is.EqualTo(texts[AppPage.Settings.NameKey]));
        shown.Shell.NewTabCommand.Execute(null);
        Assert.That(shown.TabTitle(), Is.EqualTo(texts["NewTabPageName"]));
        shown.Shell.SelectedTab = firstTab;
        Assert.That(shown.TabTitle(), Is.EqualTo(texts[AppPage.Settings.NameKey]));
    }

    /// <summary>
    /// The title row of a new shell, shown in a test window.
    /// </summary>
    private sealed class ShownRow {
        /// <summary>
        /// Shows the row of a new shell in the language of <paramref name="texts"/>, handed
        /// <paramref name="buildKind"/>.
        /// </summary>
        public ShownRow(ILocalizedTexts texts, BuildKind buildKind) {
            Shell = TestShell.Create(texts, ShellTestData.Version, buildKind).Shell;
            View = new() { DataContext = Shell };
            Window = TestWindows.Show(View, WindowWidth, WindowHeight);
            TestInput.Settle(Window);
        }

        /// <summary>
        /// The shell the row shows.
        /// </summary>
        public ShellViewModel Shell { get; }

        /// <summary>
        /// The view of the row.
        /// </summary>
        public TitleRowView View { get; }

        /// <summary>
        /// The test window that holds the view.
        /// </summary>
        private Window Window { get; }

        /// <summary>
        /// The title the row shows, once the window has settled.
        /// </summary>
        public string? TabTitle() {
            TestInput.Settle(Window);
            return View.FindControl<TextBlock>("TabTitle")!.Text;
        }
    }
}