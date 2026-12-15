using System.ComponentModel;
using System.Runtime.CompilerServices;
using System.Windows.Input;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ToastDisplay;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Elements.Tree;

/// <summary>
/// The window's tree: the header given at the top, the title row under it, the page area with the back and forward
/// buttons of the shown page's history above the selected tab's page and the toasts laid over the page, and the status
/// bar at the bottom. The tree follows the shell, the selected tab, the shown page's history, the toasts and the
/// language.
/// </summary>
public sealed class WindowTree {
    /// <summary>
    /// The key of the window's title text.
    /// </summary>
    private const string WindowTitleKey = "WindowTitle";

    /// <summary>
    /// The text of a toast's close button.
    /// </summary>
    private const string ToastCloseText = "×";

    /// <summary>
    /// The shell whose selected tab the tree shows.
    /// </summary>
    private readonly IShellViewModel shell;

    /// <summary>
    /// The toasts that the tree lays over the page.
    /// </summary>
    private readonly IToastList toasts;

    /// <summary>
    /// Gives the element of a page.
    /// </summary>
    private readonly Func<IPageViewModel, Element> pageContent;

    /// <summary>
    /// The title of the selected tab in the title row.
    /// </summary>
    private readonly TextElement tabTitle = new() { Fills = true };

    /// <summary>
    /// The word for the kind of build in the title row.
    /// </summary>
    private readonly TextElement buildKind = new() { Role = ElementRole.Caption };

    /// <summary>
    /// The back and forward buttons, shown while the shown page's history holds more than one entry.
    /// </summary>
    private readonly ContainerElement historyButtons =
        new() { Role = ElementRole.Toolbar, Direction = ContainerDirection.Horizontal };

    /// <summary>
    /// The back button, enabled while an entry lies behind the current one.
    /// </summary>
    private readonly ButtonElement backButton;

    /// <summary>
    /// The forward button, enabled while an entry lies ahead of the current one.
    /// </summary>
    private readonly ButtonElement forwardButton;

    /// <summary>
    /// The space that holds the element of the shown page.
    /// </summary>
    private readonly ContainerElement pageSlot = new() { Direction = ContainerDirection.Layers, Fills = true };

    /// <summary>
    /// The toasts, oldest first.
    /// </summary>
    private readonly ContainerElement toastStack =
        new() { Role = ElementRole.ToastStack, Direction = ContainerDirection.Vertical };

    /// <summary>
    /// The element of each page that the page slot showed and that is still alive.
    /// </summary>
    private readonly ConditionalWeakTable<IPageViewModel, Element> pageElements = [];

    /// <summary>
    /// The element of each toast that the toast stack showed and that is still alive.
    /// </summary>
    private readonly ConditionalWeakTable<Toast, Element> toastElements = [];

    /// <summary>
    /// The selected tab, whose changes the tree follows.
    /// </summary>
    private ITabViewModel selectedTab;

    /// <summary>
    /// The page in the page slot, whose history the tree follows.
    /// </summary>
    private IPageViewModel shownPage;

    /// <summary>
    /// Builds the tree of <paramref name="shell"/> with <paramref name="header"/> at the top, each page's element from
    /// <paramref name="pageContent"/>, the toasts of <paramref name="toasts"/>, the texts of <paramref name="texts"/>
    /// and the symbols of <paramref name="symbols"/>.
    /// </summary>
    public WindowTree(IShellViewModel shell, IToastList toasts, ILocalizedTexts texts, ISymbolCharacters symbols,
        Element header, Func<IPageViewModel, Element> pageContent) {
        this.shell = shell;
        this.toasts = toasts;
        this.pageContent = pageContent;
        selectedTab = shell.SelectedTab;
        shownPage = selectedTab.Page;
        backButton = HistoryButton(symbols.ArrowLeft, history => history.GoBackCommand,
            history => history.EntriesBehind);
        forwardButton = HistoryButton(symbols.ArrowRight, history => history.GoForwardCommand,
            history => history.EntriesAhead);
        historyButtons.Children = [backButton, forwardButton];
        Window = new() {
            Title = texts[WindowTitleKey],
            Content = new ContainerElement {
                Direction = ContainerDirection.Vertical,
                Children = [
                    header,
                    TitleRow(symbols),
                    PageArea(),
                    new ContainerElement { Role = ElementRole.StatusBar },
                ],
            },
        };
        texts.LanguageChanged += (_, _) => Window.Title = texts[WindowTitleKey];
        shell.PropertyChanged += OnShellChanged;
        toasts.Changed += (_, _) => ShowToasts();
        buildKind.Text = shell.BuildKindText;
        ShowSelectedTab();
        ShowToasts();
    }

    /// <summary>
    /// The window, the root of the tree.
    /// </summary>
    public WindowElement Window { get; }

    /// <summary>
    /// The pop-up lists of the tree's own buttons: the right-click lists of the back and forward buttons.
    /// </summary>
    public IReadOnlyList<PopUpListElement> PopUpLists => [backButton.PopUp!, forwardButton.PopUp!];

    /// <summary>
    /// The title row: the grid symbol, the selected tab's title, the build's version as a badge and the word for the
    /// kind of build.
    /// </summary>
    private ContainerElement TitleRow(ISymbolCharacters symbols) => new() {
        Role = ElementRole.TitleRow,
        Direction = ContainerDirection.Horizontal,
        Children = [
            new SymbolElement { Character = symbols.Grid },
            tabTitle,
            new TextElement { Role = ElementRole.Badge, Text = shell.VersionText },
            buildKind,
        ],
    };

    /// <summary>
    /// The page area: the history buttons above the page slot, with the toasts laid over both.
    /// </summary>
    private ContainerElement PageArea() => new() {
        Direction = ContainerDirection.Layers,
        Fills = true,
        Children = [
            new ContainerElement { Direction = ContainerDirection.Vertical, Children = [historyButtons, pageSlot] },
            toastStack,
        ],
    };

    /// <summary>
    /// A button with the symbol <paramref name="character"/> that runs the command which <paramref name="move"/> picks
    /// from the shown page's history. A request for its context opens, at its left edge, a list of the entries which
    /// <paramref name="entriesThatWay"/> picks from that history, where a pick makes the entry current.
    /// </summary>
    private ButtonElement HistoryButton(string character, Func<INavigationHistory, ICommand> move,
        Func<INavigationHistory, IReadOnlyList<HistoryEntry>> entriesThatWay) {
        IReadOnlyList<HistoryEntry> listed = [];
        PopUpListElement list = new(index => shownPage.History.GoToCommand.Execute(listed[index])) {
            Alignment = PopUpAlignment.Left,
        };

        void OpenList() {
            listed = entriesThatWay(shownPage.History);
            list.Items = [.. listed.Select(entry => new TextElement { Text = entry.Text })];
            list.Open();
        }

        return new(() => move(shownPage.History).Execute(null), OpenList) {
            Content = new SymbolElement { Character = character },
            PopUp = list,
        };
    }

    /// <summary>
    /// Shows the word for the kind of build, and the selected tab when the shell selected another.
    /// </summary>
    private void OnShellChanged(object? sender, PropertyChangedEventArgs change) {
        buildKind.Text = shell.BuildKindText;

        if (change.PropertyName == nameof(IShellViewModel.SelectedTab)) {
            ShowSelectedTab();
        }
    }

    /// <summary>
    /// Shows the selected tab's title, and its page when the tab shows another.
    /// </summary>
    private void OnTabChanged(object? sender, PropertyChangedEventArgs change) {
        tabTitle.Text = selectedTab.Title;

        if (change.PropertyName == nameof(ITabViewModel.Page)) {
            ShowPage();
        }
    }

    /// <summary>
    /// Shows the history buttons of the shown page's history.
    /// </summary>
    private void OnHistoryChanged(object? sender, PropertyChangedEventArgs change) => ShowHistory();

    /// <summary>
    /// Follows the shell's selected tab instead of the one followed so far, and shows its title and page.
    /// </summary>
    private void ShowSelectedTab() {
        selectedTab.PropertyChanged -= OnTabChanged;
        selectedTab = shell.SelectedTab;
        selectedTab.PropertyChanged += OnTabChanged;
        tabTitle.Text = selectedTab.Title;
        ShowPage();
    }

    /// <summary>
    /// Puts the element of the selected tab's page into the page slot, the same element each time the page comes back,
    /// follows that page's history instead of the one followed so far, and shows its history buttons.
    /// </summary>
    private void ShowPage() {
        shownPage.History.PropertyChanged -= OnHistoryChanged;
        shownPage = selectedTab.Page;
        shownPage.History.PropertyChanged += OnHistoryChanged;
        pageSlot.Children = [pageElements.GetValue(shownPage, pageContent.Invoke)];
        ShowHistory();
    }

    /// <summary>
    /// Shows the history buttons while the shown page's history holds more than one entry, and enables each while an
    /// entry lies its way.
    /// </summary>
    private void ShowHistory() {
        INavigationHistory history = shownPage.History;
        historyButtons.IsShown = history.HasMoreThanOneEntry;
        backButton.IsEnabled = history.CanGoBack;
        forwardButton.IsEnabled = history.CanGoForward;
    }

    /// <summary>
    /// Puts an element for each toast on screen into the toast stack, oldest first. A toast keeps its element while it
    /// stays on screen.
    /// </summary>
    private void ShowToasts() =>
        toastStack.Children = [.. toasts.Toasts.Select(toast => toastElements.GetValue(toast, ToastElement))];

    /// <summary>
    /// The element of <paramref name="toast"/>: its title and text, and the button that closes it.
    /// </summary>
    private ContainerElement ToastElement(Toast toast) => new() {
        Role = ElementRole.Toast,
        Direction = ContainerDirection.Horizontal,
        Children = [
            new ContainerElement {
                Direction = ContainerDirection.Vertical,
                Fills = true,
                Children = [
                    new TextElement { Role = ElementRole.Strong, Text = toast.Title },
                    new TextElement { Role = ElementRole.Paragraph, Text = toast.Text },
                ],
            },
            new ButtonElement(() => toasts.Close(toast)) { Content = new TextElement { Text = ToastCloseText } },
        ],
    };
}