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
    private const string _windowTitleKey = "WindowTitle";

    /// <summary>
    /// The key of the accessible name of the button that minimizes the window.
    /// </summary>
    private const string _minimizeButtonNameKey = "MinimizeButtonName";

    /// <summary>
    /// The key of the accessible name of the button that maximizes and restores the window.
    /// </summary>
    private const string _maximizeButtonNameKey = "MaximizeButtonName";

    /// <summary>
    /// The key of the accessible name of the button that closes the window.
    /// </summary>
    private const string _closeButtonNameKey = "CloseWindowButtonName";

    /// <summary>
    /// The key of the accessible name of the back button.
    /// </summary>
    private const string _backButtonNameKey = "BackButtonName";

    /// <summary>
    /// The key of the accessible name of the forward button.
    /// </summary>
    private const string _forwardButtonNameKey = "ForwardButtonName";

    /// <summary>
    /// The key of the accessible name of a toast's close button.
    /// </summary>
    private const string _closeToastButtonNameKey = "CloseToastButtonName";

    /// <summary>
    /// The text of a toast's close button.
    /// </summary>
    private const string _toastCloseText = "×";

    /// <summary>
    /// The shell whose selected tab the tree shows.
    /// </summary>
    private readonly IShellViewModel _shell;

    /// <summary>
    /// The toasts that the tree lays over the page.
    /// </summary>
    private readonly IToastList _toasts;

    /// <summary>
    /// The interface texts in the selected language.
    /// </summary>
    private readonly ILocalizedTexts _texts;

    /// <summary>
    /// Gives the element of a page.
    /// </summary>
    private readonly Func<IPageViewModel, Element> _pageContent;

    /// <summary>
    /// The title of the selected tab in the title row.
    /// </summary>
    private readonly TextElement _tabTitle = new() { Fills = true };

    /// <summary>
    /// The word for the kind of build in the title row.
    /// </summary>
    private readonly TextElement _buildKind = new() { Role = ElementRole.Caption };

    /// <summary>
    /// The back and forward buttons, shown while the shown page's history holds more than one entry.
    /// </summary>
    private readonly ContainerElement _historyButtons =
        new() { Role = ElementRole.Toolbar, Direction = ContainerDirection.Horizontal };

    /// <summary>
    /// The back button, enabled while an entry lies behind the current one.
    /// </summary>
    private readonly ButtonElement _backButton;

    /// <summary>
    /// The forward button, enabled while an entry lies ahead of the current one.
    /// </summary>
    private readonly ButtonElement _forwardButton;

    /// <summary>
    /// The space that holds the element of the shown page.
    /// </summary>
    private readonly ContainerElement _pageSlot = new() { Direction = ContainerDirection.Layers, Fills = true };

    /// <summary>
    /// The toasts, oldest first.
    /// </summary>
    private readonly ContainerElement _toastStack =
        new() { Role = ElementRole.ToastStack, Direction = ContainerDirection.Vertical };

    /// <summary>
    /// The element of each page that the page slot showed and that is still alive.
    /// </summary>
    private readonly ConditionalWeakTable<IPageViewModel, Element> _pageElements = [];

    /// <summary>
    /// The element of each toast that the toast stack showed and that is still alive.
    /// </summary>
    private readonly ConditionalWeakTable<Toast, Element> _toastElements = [];

    /// <summary>
    /// The close button of each toast in <see cref="_toastElements"/>.
    /// </summary>
    private readonly ConditionalWeakTable<Toast, ButtonElement> _toastCloseButtons = [];

    /// <summary>
    /// The selected tab, whose changes the tree follows.
    /// </summary>
    private ITabViewModel _selectedTab;

    /// <summary>
    /// The page in the page slot, whose history the tree follows.
    /// </summary>
    private IPageViewModel _shownPage;

    /// <summary>
    /// Builds the tree of <paramref name="shell"/> with <paramref name="header"/> at the top, each page's element from
    /// <paramref name="pageContent"/>, the toasts of <paramref name="toasts"/>, the texts of <paramref name="texts"/>
    /// and the symbols of <paramref name="symbols"/>.
    /// </summary>
    public WindowTree(IShellViewModel shell, IToastList toasts, ILocalizedTexts texts, ISymbolCharacters symbols,
        Element header, Func<IPageViewModel, Element> pageContent) {
        _shell = shell;
        _toasts = toasts;
        _texts = texts;
        _pageContent = pageContent;
        _selectedTab = shell.SelectedTab;
        _shownPage = _selectedTab.Page;
        _backButton = HistoryButton(symbols.ArrowLeft, history => history.GoBackCommand,
            history => history.EntriesBehind);
        _forwardButton = HistoryButton(symbols.ArrowRight, history => history.GoForwardCommand,
            history => history.EntriesAhead);
        _historyButtons.Children = [_backButton, _forwardButton];
        Window = new() {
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
        ShowWindowTexts(texts);
        texts.LanguageChanged += (_, _) => ShowWindowTexts(texts);
        texts.LanguageChanged += (_, _) => ShowTexts();
        shell.PropertyChanged += OnShellChanged;
        toasts.Changed += (_, _) => ShowToasts();
        _buildKind.Text = shell.BuildKindText;
        ShowSelectedTab();
        ShowToasts();
        ShowTexts();
    }

    /// <summary>
    /// The window, the root of the tree.
    /// </summary>
    public WindowElement Window { get; }

    /// <summary>
    /// Puts the title of the window and the names of its buttons into the window in the current language.
    /// </summary>
    private void ShowWindowTexts(ILocalizedTexts texts) {
        Window.Title = texts[_windowTitleKey];
        Window.MinimizeButtonName = texts[_minimizeButtonNameKey];
        Window.MaximizeButtonName = texts[_maximizeButtonNameKey];
        Window.CloseButtonName = texts[_closeButtonNameKey];
    }

    /// <summary>
    /// The pop-up lists of the tree's own buttons: the right-click lists of the back and forward buttons.
    /// </summary>
    public IReadOnlyList<PopUpListElement> PopUpLists => [_backButton.PopUp!, _forwardButton.PopUp!];

    /// <summary>
    /// The title row: the grid symbol, the selected tab's title, the build's version as a badge and the word for the
    /// kind of build.
    /// </summary>
    private ContainerElement TitleRow(ISymbolCharacters symbols) => new() {
        Role = ElementRole.TitleRow,
        Direction = ContainerDirection.Horizontal,
        Children = [
            new SymbolElement { Character = symbols.Grid },
            _tabTitle,
            new TextElement { Role = ElementRole.Badge, Text = _shell.VersionText },
            _buildKind,
        ],
    };

    /// <summary>
    /// The page area: the history buttons above the page slot, with the toasts laid over both.
    /// </summary>
    private ContainerElement PageArea() => new() {
        Direction = ContainerDirection.Layers,
        Fills = true,
        Children = [
            new ContainerElement { Direction = ContainerDirection.Vertical, Children = [_historyButtons, _pageSlot] },
            _toastStack,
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
        PopUpListElement list = new(index => _shownPage.History.GoToCommand.Execute(listed[index])) {
            Alignment = PopUpAlignment.Left,
        };

        void OpenList() {
            listed = entriesThatWay(_shownPage.History);
            list.Items = [.. listed.Select(entry => new TextElement { Text = entry.Text })];
            list.Open();
        }

        return new(() => move(_shownPage.History).Execute(null), OpenList) {
            Content = new SymbolElement { Character = character },
            PopUp = list,
        };
    }

    /// <summary>
    /// Shows the word for the kind of build, and the selected tab when the shell selected another.
    /// </summary>
    private void OnShellChanged(object? sender, PropertyChangedEventArgs change) {
        _buildKind.Text = _shell.BuildKindText;

        if (change.PropertyName == nameof(IShellViewModel.SelectedTab)) {
            ShowSelectedTab();
        }
    }

    /// <summary>
    /// Shows the selected tab's title, and its page when the tab shows another.
    /// </summary>
    private void OnTabChanged(object? sender, PropertyChangedEventArgs change) {
        _tabTitle.Text = _selectedTab.Title;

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
        _selectedTab.PropertyChanged -= OnTabChanged;
        _selectedTab = _shell.SelectedTab;
        _selectedTab.PropertyChanged += OnTabChanged;
        _tabTitle.Text = _selectedTab.Title;
        ShowPage();
    }

    /// <summary>
    /// Puts the element of the selected tab's page into the page slot, the same element each time the page comes back,
    /// follows that page's history instead of the one followed so far, and shows its history buttons.
    /// </summary>
    private void ShowPage() {
        _shownPage.History.PropertyChanged -= OnHistoryChanged;
        _shownPage = _selectedTab.Page;
        _shownPage.History.PropertyChanged += OnHistoryChanged;
        _pageSlot.Children = [_pageElements.GetValue(_shownPage, _pageContent.Invoke)];
        ShowHistory();
    }

    /// <summary>
    /// Shows the history buttons while the shown page's history holds more than one entry, and enables each while an
    /// entry lies its way.
    /// </summary>
    private void ShowHistory() {
        INavigationHistory history = _shownPage.History;
        _historyButtons.IsShown = history.HasMoreThanOneEntry;
        _backButton.IsEnabled = history.CanGoBack;
        _forwardButton.IsEnabled = history.CanGoForward;
    }

    /// <summary>
    /// Puts an element for each toast on screen into the toast stack, oldest first, and names its close button. A toast
    /// keeps its element while it stays on screen.
    /// </summary>
    private void ShowToasts() {
        _toastStack.Children = [.. _toasts.Toasts.Select(toast => _toastElements.GetValue(toast, ToastElement))];
        NameToastCloseButtons();
    }

    /// <summary>
    /// Gives the close button of each toast on screen its accessible name in the current language.
    /// </summary>
    private void NameToastCloseButtons() => _toasts.Toasts.ToList()
        .ForEach(toast => CloseButtonOf(toast).AccessibleName = _texts[_closeToastButtonNameKey]);

    /// <summary>
    /// Puts the texts in the current language into the tree: the window's title and the accessible names of the back
    /// button, the forward button and the close button of each toast on screen.
    /// </summary>
    private void ShowTexts() {
        Window.Title = _texts[_windowTitleKey];
        _backButton.AccessibleName = _texts[_backButtonNameKey];
        _forwardButton.AccessibleName = _texts[_forwardButtonNameKey];
        NameToastCloseButtons();
    }

    /// <summary>
    /// The button that closes <paramref name="toast"/>, the same one each time while the toast lives.
    /// </summary>
    private ButtonElement CloseButtonOf(Toast toast) => _toastCloseButtons.GetValue(toast, _ =>
        new(() => _toasts.Close(toast)) { Content = new TextElement { Text = _toastCloseText } });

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
            CloseButtonOf(toast),
        ],
    };
}