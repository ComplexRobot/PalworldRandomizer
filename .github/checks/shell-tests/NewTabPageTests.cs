using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless.NUnit;
using Avalonia.VisualTree;
using NUnit.Framework;
using PalworldRandomizer.Presentation.Elements;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.ViewModels;

namespace ShellTests;

/// <summary>
/// Headless tests of the drawn New Tab page in the drawn window's tree of a test shell.
/// </summary>
public sealed class NewTabPageTests {
    /// <summary>
    /// The width of the test window.
    /// </summary>
    private const double _windowWidth = 800;

    /// <summary>
    /// The height of the test window.
    /// </summary>
    private const double _windowHeight = 700;

    /// <summary>
    /// A search that only the name of the Pal Spawn Editor holds.
    /// </summary>
    private const string _editorSearch = "edit";

    /// <summary>
    /// A search that no page's name holds.
    /// </summary>
    private const string _unmatchedSearch = "no such page";

    /// <summary>
    /// The texts the shell of each test uses.
    /// </summary>
    private readonly ILocalizedTexts _texts = ShellTestData.English();

    /// <summary>
    /// Typing into the search box narrows the buttons to the pages whose name holds the typed text.
    /// </summary>
    [AvaloniaTest]
    public void TypingNarrowsTheButtons() {
        ShownPage shown = new(_texts);
        Assert.That(shown.ButtonNames(), Is.EqualTo(AppPage.All.Select(page => _texts[page.NameKey])));
        shown.Search(_editorSearch);
        Assert.That(shown.ButtonNames(), Is.EqualTo((string[])[_texts[AppPage.SpawnEditor.NameKey]]));
    }

    /// <summary>
    /// Each button shows the page's symbol, its name, and a line with its description under the name.
    /// </summary>
    [AvaloniaTest]
    public void EachButtonShowsALineUnderItsName() {
        ShownPage shown = new(_texts);
        List<ButtonElement> buttons = shown.ButtonElements();
        Assert.That(buttons, Has.Count.EqualTo(AppPage.All.Count));
        buttons.Zip(AppPage.All).ToList().ForEach(pair => {
            Button drawn = shown.Window.ButtonOf(pair.First);
            Assert.That(drawn.GetVisualDescendants().OfType<TextBlock>().Select(text => text.Text),
                Does.Contain(shown.Window.Symbols.PageChoiceCharacter(shown.Choice(pair.Second))));
            List<TextBlock> lines = [.. LinesOf(pair.First).Select(shown.Window.TextOf)];
            Assert.That(lines.Select(line => line.Text),
                Is.EqualTo((string[])[_texts[pair.Second.NameKey], _texts[pair.Second.DescriptionKey]]));
            Assert.That(Top(lines[1], drawn), Is.GreaterThanOrEqualTo(Top(lines[0], drawn) + lines[0].Bounds.Height));
        });
    }

    /// <summary>
    /// A search that no page matches shows the text that says so and no button.
    /// </summary>
    [AvaloniaTest]
    public void SearchWithNoMatchShowsTheTextAndNoButton() {
        ShownPage shown = new(_texts);
        Assert.That(shown.NoMatchText.IsEffectivelyVisible, Is.False);
        shown.Search(_unmatchedSearch);
        Assert.That(shown.DrawnButtons(), Is.Empty);
        Assert.That(shown.NoMatchText.IsEffectivelyVisible, Is.True);
        Assert.That(shown.NoMatchText.Text, Is.EqualTo(_texts["NoMatchingPages"]));
        Assert.That(shown.NoMatchText.Bounds.Height, Is.GreaterThan(0));
    }

    /// <summary>
    /// A click on a button replaces the page of the shell's selected tab with the chosen page.
    /// </summary>
    [AvaloniaTest]
    public void ClickOnAButtonReplacesTheSelectedTabsPage() {
        ShownPage shown = new(_texts);
        ITabViewModel tab = shown.Window.Shell.SelectedTab;
        ButtonElement settingsButton = shown.ButtonElements()[AppPage.All.ToList().IndexOf(AppPage.Settings)];
        shown.Window.Click(shown.Window.ButtonOf(settingsButton));
        Assert.That(shown.Window.Shell.SelectedTab, Is.SameAs(tab));
        Assert.That(tab.Page, Is.InstanceOf<ITitlePageViewModel>());
        Assert.That(tab.Page.AppPage, Is.EqualTo(AppPage.Settings));
    }

    /// <summary>
    /// The distance from the top of <paramref name="ancestor"/> to the top of <paramref name="line"/>.
    /// </summary>
    private static double Top(TextBlock line, Visual ancestor) => line.TranslatePoint(new(0, 0), ancestor)!.Value.Y;

    /// <summary>
    /// The name and the description that the page button <paramref name="button"/> shows, one under the other.
    /// </summary>
    private static List<TextElement> LinesOf(ButtonElement button) =>
        [.. ((ContainerElement)((ContainerElement)button.Content).Children[1]).Children.Cast<TextElement>()];

    /// <summary>
    /// The New Tab page of a new shell's selected tab, drawn in the drawn window's tree in a test window.
    /// </summary>
    /// <param name="texts">The texts of the new shell.</param>
    private sealed class ShownPage(ILocalizedTexts texts) {
        /// <summary>
        /// The drawn tree of a new shell in the language of the texts the page was made with, shown in a test window.
        /// </summary>
        public ShownWindow Window { get; } = ShownWindow.Alone(
            TestShell.Create(texts, ShellTestData.Version, BuildKind.Desktop), _windowWidth, _windowHeight);

        /// <summary>
        /// The drawn text for a search with no match.
        /// </summary>
        public TextBlock NoMatchText => Window.TextOf((TextElement)Layers.Children[1]);

        /// <summary>
        /// The column of the page: the search box, and the layers of the buttons and the text for no match.
        /// </summary>
        private ContainerElement Column =>
            (ContainerElement)((ContainerElement)Window.PageSlot.Children[0]).Children[0];

        /// <summary>
        /// The layers that hold the container of the buttons and the text for a search with no match.
        /// </summary>
        private ContainerElement Layers => (ContainerElement)Column.Children[1];

        /// <summary>
        /// The elements of the page buttons, in order.
        /// </summary>
        public List<ButtonElement> ButtonElements() =>
            [.. ((ContainerElement)Layers.Children[0]).Children.Cast<ButtonElement>()];

        /// <summary>
        /// The buttons drawn in the container of the page buttons.
        /// </summary>
        public List<Button> DrawnButtons() =>
            [.. Window.Drawn<Control>(Layers.Children[0]).GetVisualDescendants().OfType<Button>()];

        /// <summary>
        /// The drawn names on the page buttons, in order.
        /// </summary>
        public List<string?> ButtonNames() {
            Window.Settle();
            return [.. ButtonElements().Select(button => Window.TextOf(LinesOf(button)[0]).Text)];
        }

        /// <summary>
        /// The choice of <paramref name="page"/> on the New Tab page.
        /// </summary>
        public PageChoice Choice(AppPage page) => ((INewTabPageViewModel)Window.Shell.SelectedTab.Page).MatchingPages
            .Single(choice => choice.AppPage == page);

        /// <summary>
        /// Focuses the drawn search box and types <paramref name="text"/> into it.
        /// </summary>
        public void Search(string text) {
            TextBox searchBox = Window.Drawn<TextBox>(Column.Children[0]);
            searchBox.Focus();
            Assert.That(searchBox.IsFocused, Is.True);
            TestInput.Type(Window.Window, text);
            Assert.That(searchBox.Text, Is.EqualTo(text));
        }
    }
}