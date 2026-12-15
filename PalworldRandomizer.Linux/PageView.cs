using System.ComponentModel;
using PalworldRandomizer.Presentation.Localization;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Linux;

/// <summary>
/// The page of the shell's selected tab, drawn by the page view of the page's kind: a
/// <see cref="NewTabPageView"/> for an <see cref="INewTabPageViewModel"/> and a <see cref="TitlePageView"/> for an
/// <see cref="ITitlePageViewModel"/>.
/// </summary>
internal sealed class PageView {
    /// <summary>
    /// No space between the children of the widget, which holds one page view.
    /// </summary>
    private const int NoSpacing = 0;

    /// <summary>
    /// Shows the page of the selected tab of <paramref name="shell"/> and follows the changes of the selected tab and
    /// of its page. A New Tab page shows the texts of <paramref name="texts"/> and the symbols of
    /// <paramref name="symbolCharacters"/>.
    /// </summary>
    public PageView(IShellViewModel shell, ILocalizedTexts texts, ISymbolCharacters symbolCharacters) {
        Shell = shell;
        Texts = texts;
        SymbolCharacters = symbolCharacters;
        SelectedTab = shell.SelectedTab;
        ShownPage = PageViewOf(SelectedTab.Page);
        Widget.Append(ShownPage.Widget);
        SelectedTab.PropertyChanged += OnTabChanged;
        shell.PropertyChanged += OnShellChanged;
    }

    /// <summary>
    /// The widget that holds the page view of the shown page.
    /// </summary>
    public Gtk.Box Widget { get; } = Gtk.Box.New(Gtk.Orientation.Vertical, NoSpacing);

    /// <summary>
    /// The shell whose selected tab's page is shown.
    /// </summary>
    private IShellViewModel Shell { get; }

    /// <summary>
    /// The interface texts in the selected language.
    /// </summary>
    private ILocalizedTexts Texts { get; }

    /// <summary>
    /// The characters of the symbols in the Fluent symbol font.
    /// </summary>
    private ISymbolCharacters SymbolCharacters { get; }

    /// <summary>
    /// The tab whose page is shown.
    /// </summary>
    private ITabViewModel SelectedTab { get; set; }

    /// <summary>
    /// The page view of the page shown.
    /// </summary>
    private IPageView ShownPage { get; set; }

    /// <summary>
    /// The page view that draws <paramref name="page"/>.
    /// </summary>
    /// <exception cref="ArgumentOutOfRangeException">No page view draws the page's kind.</exception>
    private IPageView PageViewOf(IPageViewModel page) => page switch {
        INewTabPageViewModel newTabPage => new NewTabPageView(newTabPage, Texts, SymbolCharacters),
        ITitlePageViewModel titlePage => new TitlePageView(titlePage),
        _ => throw new ArgumentOutOfRangeException(nameof(page)),
    };

    /// <summary>
    /// Shows <paramref name="page"/> in place of the page shown.
    /// </summary>
    private void Show(IPageViewModel page) {
        ShownPage.Dispose();
        Widget.Remove(ShownPage.Widget);
        ShownPage = PageViewOf(page);
        Widget.Append(ShownPage.Widget);
    }

    /// <summary>
    /// Follows the shell's new selected tab and shows its page when the shell reports a change of the selected tab.
    /// </summary>
    private void OnShellChanged(object? sender, PropertyChangedEventArgs change) {
        if (change.PropertyName == nameof(IShellViewModel.SelectedTab)) {
            SelectedTab.PropertyChanged -= OnTabChanged;
            SelectedTab = Shell.SelectedTab;
            SelectedTab.PropertyChanged += OnTabChanged;
            Show(SelectedTab.Page);
        }
    }

    /// <summary>
    /// Shows the selected tab's new page when the tab reports a change of its page.
    /// </summary>
    private void OnTabChanged(object? sender, PropertyChangedEventArgs change) {
        if (change.PropertyName == nameof(ITabViewModel.Page)) {
            Show(SelectedTab.Page);
        }
    }
}