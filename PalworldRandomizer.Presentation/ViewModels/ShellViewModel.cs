using System.Collections.ObjectModel;
using System.Windows.Input;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The app shell. It starts with one tab that shows the New Tab page, and runs the time of each Undo item on the
/// clock it was given.
/// </summary>
public sealed partial class ShellViewModel : ObservableObject, IShellViewModel {
    /// <summary>
    /// The key of the word Desktop.
    /// </summary>
    private const string _desktopBuildKey = "DesktopBuild";

    /// <summary>
    /// The key of the word Browser.
    /// </summary>
    private const string _browserBuildKey = "BrowserBuild";

    /// <summary>
    /// The character that starts the build metadata of a version, which the version text leaves out.
    /// </summary>
    private const char _versionMetadataStart = '+';

    /// <summary>
    /// How long an Undo item stays in the strip.
    /// </summary>
    private static readonly TimeSpan _undoItemLifetime = TimeSpan.FromSeconds(30);

    /// <summary>
    /// The texts in the current language.
    /// </summary>
    private readonly ILocalizedTexts _texts;

    /// <summary>
    /// The clock that the Undo items wait on.
    /// </summary>
    private readonly TimeProvider _timeProvider;

    /// <summary>
    /// The key of the word for the kind of build.
    /// </summary>
    private string BuildKindKey { get; }

    /// <summary>
    /// The entries of the strip in their order.
    /// </summary>
    private readonly ObservableCollection<object> _entries = [];

    /// <summary>
    /// The Undo items that are still in the strip, in the order their tabs were closed.
    /// </summary>
    private readonly List<IClosedTabViewModel> _closedTabs = [];

    /// <summary>
    /// The selected tab.
    /// </summary>
    private ITabViewModel _selectedTab;

    /// <summary>
    /// Starts the shell with one New Tab page in the language of <paramref name="texts"/>. It holds
    /// <paramref name="languageSelector"/>, Undo items wait on <paramref name="timeProvider"/>, and the title row shows
    /// <paramref name="informationalVersion"/> and the word for <paramref name="buildKind"/>.
    /// </summary>
    public ShellViewModel(ILocalizedTexts texts, ILanguageSelectorViewModel languageSelector,
        TimeProvider timeProvider, string informationalVersion, BuildKind buildKind) {
        _texts = texts;
        LanguageSelector = languageSelector;
        _timeProvider = timeProvider;
        BuildKindKey = buildKind switch {
            BuildKind.Desktop => _desktopBuildKey,
            BuildKind.Browser => _browserBuildKey,
            _ => throw new ArgumentOutOfRangeException(nameof(buildKind), buildKind, null),
        };
        Entries = new(_entries);
        VersionText = informationalVersion.Split(_versionMetadataStart)[0];
        _selectedTab = Append(NewTabPageTab());
        TabStrip = new TabStrip(this);
        texts.LanguageChanged += (_, _) => OnPropertyChanged(nameof(BuildKindText));
    }

    /// <inheritdoc/>
    public ReadOnlyObservableCollection<object> Entries { get; }

    /// <inheritdoc/>
    public ITabViewModel SelectedTab {
        get => _selectedTab;
        set => SetProperty(ref _selectedTab, value);
    }

    /// <inheritdoc/>
    public string VersionText { get; }

    /// <inheritdoc/>
    public string BuildKindText => _texts[BuildKindKey];

    /// <inheritdoc/>
    public ILanguageSelectorViewModel LanguageSelector { get; }

    /// <inheritdoc/>
    public ITabStrip TabStrip { get; }

    /// <inheritdoc/>
    ICommand IShellViewModel.NewTabCommand => NewTabCommand;

    /// <inheritdoc/>
    ICommand IShellViewModel.CloseTabCommand => CloseTabCommand;

    /// <inheritdoc/>
    ICommand IShellViewModel.CloseSelectedTabCommand => CloseSelectedTabCommand;

    /// <inheritdoc/>
    ICommand IShellViewModel.RestoreTabCommand => RestoreTabCommand;

    /// <inheritdoc/>
    ICommand IShellViewModel.RestoreLastClosedTabCommand => RestoreLastClosedTabCommand;

    /// <inheritdoc/>
    ICommand IShellViewModel.OpenSettingsCommand => OpenSettingsCommand;

    /// <inheritdoc/>
    ICommand IShellViewModel.SelectNextTabCommand => SelectNextTabCommand;

    /// <inheritdoc/>
    ICommand IShellViewModel.SelectPreviousTabCommand => SelectPreviousTabCommand;

    /// <inheritdoc/>
    ICommand IShellViewModel.SelectTabByNumberCommand => SelectTabByNumberCommand;

    /// <inheritdoc/>
    public void MoveTab(ITabViewModel tab, int index) {
        int currentIndex = _entries.IndexOf(tab);

        if (currentIndex >= 0) {
            _entries.Move(currentIndex, index);
        }
    }

    /// <summary>
    /// Adds a tab with a New Tab page after the last entry and selects it.
    /// </summary>
    [RelayCommand]
    private void NewTab() => SelectedTab = Append(NewTabPageTab());

    /// <summary>
    /// Puts an Undo item in the place of <paramref name="tab"/>. When the tab was selected, selects the next tab to
    /// the right, else the one to the left, else a new tab with a New Tab page right after the Undo item. Does nothing
    /// when the tab is no longer among the entries.
    /// </summary>
    [RelayCommand]
    private void CloseTab(ITabViewModel tab) {
        int index = _entries.IndexOf(tab);

        if (index < 0) {
            return;
        }

        bool wasSelected = tab == SelectedTab;
        ClosedTabViewModel closedTab = new(tab);
        _entries[index] = closedTab;
        _closedTabs.Add(closedTab);
        _ = RemoveWhenExpired(closedTab);

        if (wasSelected) {
            SelectedTab = _entries.Skip(index + 1).OfType<ITabViewModel>().FirstOrDefault()
                ?? _entries.Take(index).OfType<ITabViewModel>().LastOrDefault()
                ?? Insert(index + 1, NewTabPageTab());
        }
    }

    /// <summary>
    /// Closes the selected tab.
    /// </summary>
    [RelayCommand]
    private void CloseSelectedTab() => CloseTab(SelectedTab);

    /// <summary>
    /// Puts the tab of <paramref name="closedTab"/> in the Undo item's place and selects it. Does nothing when the
    /// Undo item is no longer among the entries.
    /// </summary>
    [RelayCommand]
    private void RestoreTab(IClosedTabViewModel closedTab) {
        int index = _entries.IndexOf(closedTab);

        if (index >= 0) {
            _entries[index] = closedTab.ClosedTab;
            _closedTabs.Remove(closedTab);
            SelectedTab = closedTab.ClosedTab;
        }
    }

    /// <summary>
    /// Restores the tab of the newest Undo item that is still in the strip. Does nothing when the strip holds no Undo
    /// item.
    /// </summary>
    [RelayCommand]
    private void RestoreLastClosedTab() {
        if (_closedTabs.LastOrDefault() is { } closedTab) {
            RestoreTab(closedTab);
        }
    }

    /// <summary>
    /// Selects the first tab whose page is the Settings page, or adds a tab with the Settings page after the last
    /// entry and selects it.
    /// </summary>
    [RelayCommand]
    private void OpenSettings() =>
        SelectedTab = Tabs().FirstOrDefault(tab => tab.Page.AppPage == AppPage.Settings)
            ?? Append(new TabViewModel(Page(AppPage.Settings)));

    /// <summary>
    /// Selects the tab after the selected one, or the first tab when the selected one is the last.
    /// </summary>
    [RelayCommand]
    private void SelectNextTab() {
        List<ITabViewModel> tabs = Tabs();
        SelectedTab = tabs[(tabs.IndexOf(SelectedTab) + 1) % tabs.Count];
    }

    /// <summary>
    /// Selects the tab before the selected one, or the last tab when the selected one is the first.
    /// </summary>
    [RelayCommand]
    private void SelectPreviousTab() {
        List<ITabViewModel> tabs = Tabs();
        SelectedTab = tabs[(tabs.IndexOf(SelectedTab) + tabs.Count - 1) % tabs.Count];
    }

    /// <summary>
    /// Selects the tab of <paramref name="number"/>, counting the tabs from 1 and skipping Undo items. Does nothing
    /// when the strip holds fewer tabs than <paramref name="number"/>.
    /// </summary>
    [RelayCommand]
    private void SelectTabByNumber(int number) {
        if (Tabs().ElementAtOrDefault(number - 1) is { } tab) {
            SelectedTab = tab;
        }
    }

    /// <summary>
    /// The tabs of the strip in their order, without the Undo items.
    /// </summary>
    private List<ITabViewModel> Tabs() => [.. _entries.OfType<ITabViewModel>()];

    /// <summary>
    /// Adds <paramref name="tab"/> after the last entry and returns it.
    /// </summary>
    private TabViewModel Append(TabViewModel tab) {
        _entries.Add(tab);
        return tab;
    }

    /// <summary>
    /// Puts <paramref name="tab"/> at <paramref name="index"/> of the entries and returns it.
    /// </summary>
    private TabViewModel Insert(int index, TabViewModel tab) {
        _entries.Insert(index, tab);
        return tab;
    }

    /// <summary>
    /// A new tab with a New Tab page, whose page a choice on that page replaces. The tab disposes the replaced page.
    /// </summary>
    private TabViewModel NewTabPageTab() {
        NewTabPageViewModel page = new(_texts);
        TabViewModel tab = new(page);
        page.PageChosen += (_, choice) => tab.Page = Page(choice.AppPage);
        return tab;
    }

    /// <summary>
    /// The page that shows <paramref name="appPage"/>.
    /// </summary>
    private TitlePageViewModel Page(AppPage appPage) => new(_texts, appPage);

    /// <summary>
    /// Takes <paramref name="closedTab"/> out of the strip once its time has passed on the clock and disposes its tab,
    /// unless its tab was restored before.
    /// </summary>
    private async Task RemoveWhenExpired(IClosedTabViewModel closedTab) {
        await Task.Delay(_undoItemLifetime, _timeProvider);

        if (_entries.Remove(closedTab)) {
            _closedTabs.Remove(closedTab);
            closedTab.ClosedTab.Dispose();
        }
    }
}