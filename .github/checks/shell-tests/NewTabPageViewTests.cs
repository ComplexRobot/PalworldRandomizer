using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.Input;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Headless tests of the New Tab page's view alone, in a test window of the real app.
/// </summary>
public sealed class NewTabPageViewTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double WindowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double WindowHeight = 700;

    /// <summary>
    /// A search that only the name of the Pal Spawn Editor holds.
    /// </summary>
    private const string EditorSearch = "edit";

    /// <summary>
    /// A search that no page's name holds.
    /// </summary>
    private const string UnmatchedSearch = "no such page";

    /// <summary>
    /// The texts the shell of each test uses.
    /// </summary>
    private readonly ILocalizedTexts texts = ShellTestData.English();

    /// <summary>
    /// Typing into the search box narrows the buttons to the pages whose name holds the typed text.
    /// </summary>
    [AvaloniaTest]
    public void TypingNarrowsTheButtons() {
        ShownPage shown = new(texts);
        Assert.That(shown.ButtonNames(), Is.EqualTo(AppPage.All.Select(page => texts[page.NameKey])));
        shown.Search(EditorSearch);
        Assert.That(shown.ButtonNames(), Is.EqualTo((string[])[texts[AppPage.SpawnEditor.NameKey]]));
    }

    /// <summary>
    /// Each button shows the page's symbol, its name, and a line with its description under the name.
    /// </summary>
    [AvaloniaTest]
    public void EachButtonShowsALineUnderItsName() {
        ShownPage shown = new(texts);
        List<Button> buttons = shown.Buttons();
        Assert.That(buttons.Select(button => ((PageChoice)button.DataContext!).AppPage), Is.EqualTo(AppPage.All));
        buttons.ForEach(button => {
            var choice = (PageChoice)button.DataContext!;
            Assert.That(button.GetVisualDescendants().OfType<FluentIcons.Avalonia.SymbolIcon>().Single().Symbol,
                Is.EqualTo(choice.AppPage.Symbol));
            List<TextBlock> lines = [.. button.GetVisualDescendants().OfType<TextBlock>()];
            Assert.That(lines.Select(line => line.Text),
                Is.EqualTo((string[])[texts[choice.AppPage.NameKey], texts[choice.AppPage.DescriptionKey]]));
            Assert.That(Top(lines[1], button), Is.GreaterThanOrEqualTo(Top(lines[0], button) + lines[0].Bounds.Height));
        });
    }

    /// <summary>
    /// A search that no page matches shows the text that says so and no button.
    /// </summary>
    [AvaloniaTest]
    public void SearchWithNoMatchShowsTheTextAndNoButton() {
        ShownPage shown = new(texts);
        Assert.That(shown.NoMatchText.IsEffectivelyVisible, Is.False);
        shown.Search(UnmatchedSearch);
        Assert.That(shown.Buttons(), Is.Empty);
        Assert.That(shown.NoMatchText.IsEffectivelyVisible, Is.True);
        Assert.That(shown.NoMatchText.Text, Is.EqualTo(texts["NoMatchingPages"]));
        Assert.That(shown.NoMatchText.Bounds.Height, Is.GreaterThan(0));
    }

    /// <summary>
    /// A click on a button replaces the page of the shell's selected tab with the chosen page.
    /// </summary>
    [AvaloniaTest]
    public void ClickOnAButtonReplacesTheSelectedTabsPage() {
        ShownPage shown = new(texts);
        ITabViewModel tab = shown.Shell.SelectedTab;
        TestInput.Click(shown.Buttons().Single(button => ((PageChoice)button.DataContext!).AppPage == AppPage.Settings),
            MouseButton.Left);
        Assert.That(shown.Shell.SelectedTab, Is.SameAs(tab));
        Assert.That(tab.Page, Is.InstanceOf<ITitlePageViewModel>());
        Assert.That(tab.Page.AppPage, Is.EqualTo(AppPage.Settings));
    }

    /// <summary>
    /// The distance from the top of <paramref name="ancestor"/> to the top of <paramref name="line"/>.
    /// </summary>
    private static double Top(TextBlock line, Visual ancestor) => line.TranslatePoint(new(0, 0), ancestor)!.Value.Y;

    /// <summary>
    /// The New Tab page of a new shell's selected tab, shown in its view in a test window.
    /// </summary>
    private sealed class ShownPage {
        /// <summary>
        /// Shows the page of a new shell in the language of <paramref name="texts"/>.
        /// </summary>
        public ShownPage(ILocalizedTexts texts) {
            Shell = TestShell.Create(texts, ShellTestData.Version, BuildKind.Desktop).Shell;
            View = new() { DataContext = Shell.SelectedTab.Page };
            Window = TestWindows.Show(View, WindowWidth, WindowHeight);
            TestInput.Settle(Window);
        }

        /// <summary>
        /// The shell whose selected tab shows the page.
        /// </summary>
        public ShellViewModel Shell { get; }

        /// <summary>
        /// The text for a search with no match.
        /// </summary>
        public TextBlock NoMatchText => View.FindControl<TextBlock>("NoMatchText")!;

        /// <summary>
        /// The view of the page.
        /// </summary>
        private NewTabPageView View { get; }

        /// <summary>
        /// The test window that holds the view.
        /// </summary>
        private Window Window { get; }

        /// <summary>
        /// The page buttons, in order.
        /// </summary>
        public List<Button> Buttons() =>
            [.. View.FindControl<ItemsControl>("PageButtons")!.GetVisualDescendants().OfType<Button>()];

        /// <summary>
        /// The names of the pages of the buttons, in order.
        /// </summary>
        public List<string> ButtonNames() => [.. Buttons().Select(button => ((PageChoice)button.DataContext!).Name)];

        /// <summary>
        /// Focuses the search box and types <paramref name="text"/> into it.
        /// </summary>
        public void Search(string text) {
            TextBox searchBox = View.FindControl<TextBox>("SearchBox")!;
            searchBox.Focus();
            Assert.That(searchBox.IsFocused, Is.True);
            TestInput.Type(Window, text);
            Assert.That(searchBox.Text, Is.EqualTo(text));
        }
    }
}