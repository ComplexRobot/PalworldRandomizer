using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Elements.Tree;

/// <summary>
/// Builds the element of each page that a tab shows, with its texts from <paramref name="texts"/> and its symbols from
/// <paramref name="symbols"/>.
/// </summary>
public sealed class PageTree(ILocalizedTexts texts, ISymbolCharacters symbols) {
    /// <summary>
    /// The key of the text that the search box of the New Tab page shows while it is empty.
    /// </summary>
    private const string _searchPagesHintKey = "SearchPagesHint";

    /// <summary>
    /// The key of the text that the New Tab page shows when no page matches the search.
    /// </summary>
    private const string _noMatchingPagesKey = "NoMatchingPages";

    /// <summary>
    /// A new element that shows <paramref name="page"/> and follows its changes while the page lives. Throws
    /// <see cref="ArgumentOutOfRangeException"/> for a kind of page that has no element.
    /// </summary>
    public Element ElementOf(IPageViewModel page) => page switch {
        INewTabPageViewModel newTabPage => NewTabPage(newTabPage),
        ITitlePageViewModel titlePage => TitlePage(titlePage),
        _ => throw new ArgumentOutOfRangeException(nameof(page), page, null),
    };

    /// <summary>
    /// The page's title as large wrapping text, which follows the title.
    /// </summary>
    private static TextElement TitlePage(ITitlePageViewModel page) {
        TextElement title = new() { Role = ElementRole.PageTitle, Text = page.Title };
        page.PropertyChanged += (_, _) => title.Text = page.Title;
        return title;
    }

    /// <summary>
    /// A scrolling column with the search box, and under it a large button for each matching page or, when none
    /// matches, a line of text that says so. Each change that the page reports reads its values and the texts again,
    /// and a change of the matching pages, or of every value, builds the buttons again.
    /// </summary>
    private ContainerElement NewTabPage(INewTabPageViewModel page) {
        TextBoxElement searchBox = new(text => page.SearchText = text);
        ContainerElement pageButtons = new() { Direction = ContainerDirection.Vertical };
        TextElement noMatchText = new() { Role = ElementRole.Paragraph };

        void Show(string? changedProperty) {
            searchBox.Text = page.SearchText;
            searchBox.Placeholder = texts[_searchPagesHintKey];
            noMatchText.Text = texts[_noMatchingPagesKey];
            noMatchText.IsShown = page.NoPageMatches;

            if (changedProperty is null or nameof(INewTabPageViewModel.MatchingPages)) {
                pageButtons.Children = [.. page.MatchingPages.Select(choice => PageButton(page, choice))];
            }
        }

        Show(null);
        page.PropertyChanged += (_, change) => Show(change.PropertyName);
        ContainerElement column = new() {
            Role = ElementRole.PageColumn,
            Direction = ContainerDirection.Vertical,
            Children = [
                searchBox,
                new ContainerElement { Direction = ContainerDirection.Layers, Children = [pageButtons, noMatchText] },
            ],
        };
        return new() { Direction = ContainerDirection.Vertical, Scrolls = true, Children = [column] };
    }

    /// <summary>
    /// The large button of <paramref name="choice"/>, with the page's symbol, its name and its description under the
    /// name, whose activation chooses the page on <paramref name="page"/>.
    /// </summary>
    private ButtonElement PageButton(INewTabPageViewModel page, PageChoice choice) =>
        new(() => page.ChoosePageCommand.Execute(choice)) {
            Role = ElementRole.LargeButton,
            Content = new ContainerElement {
                Direction = ContainerDirection.Horizontal,
                Children = [
                    new SymbolElement {
                        Role = ElementRole.LargeSymbol,
                        Character = symbols.PageChoiceCharacter(choice),
                    },
                    new ContainerElement {
                        Direction = ContainerDirection.Vertical,
                        Fills = true,
                        Children = [
                            new TextElement { Role = ElementRole.Heading, Text = choice.Name },
                            new TextElement { Role = ElementRole.Description, Text = choice.Description },
                        ],
                    },
                ],
            },
        };
}