using CommunityToolkit.Mvvm.ComponentModel;
using FluentIcons.Common;
using PalworldRandomizer.Presentation.Localization;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The base of every page: its title, which follows the language until the page is disposed, its symbol, the page of
/// the app it shows if any, and its navigation history.
/// </summary>
public abstract class PageViewModel : ObservableObject, IPageViewModel {
    /// <summary>
    /// The key of the page's name text.
    /// </summary>
    private string NameKey { get; }

    /// <summary>
    /// Takes the page's name from the text <paramref name="nameKey"/> of <paramref name="texts"/> and starts its
    /// history with an entry that shows that name in the current language.
    /// </summary>
    protected PageViewModel(ILocalizedTexts texts, string nameKey, Symbol symbol, AppPage? appPage) {
        Texts = texts;
        NameKey = nameKey;
        Symbol = symbol;
        AppPage = appPage;
        History = new NavigationHistory(new(() => Title));
        texts.LanguageChanged += ReportLanguageChange;
    }

    /// <inheritdoc/>
    public string Title => Texts[NameKey];

    /// <inheritdoc/>
    public Symbol Symbol { get; }

    /// <inheritdoc/>
    public AppPage? AppPage { get; }

    /// <inheritdoc/>
    public INavigationHistory History { get; }

    /// <summary>
    /// The texts in the current language.
    /// </summary>
    protected ILocalizedTexts Texts { get; }

    /// <summary>
    /// Stops listening to the texts, so that the texts no longer hold the page and its values no longer report a
    /// change of language.
    /// </summary>
    public void Dispose() => Texts.LanguageChanged -= ReportLanguageChange;

    /// <summary>
    /// Reports the values that depend on the language once the language has changed.
    /// </summary>
    protected virtual void OnLanguageChanged() => OnPropertyChanged(nameof(Title));

    /// <summary>
    /// Calls <see cref="OnLanguageChanged"/> when the texts report a change of language.
    /// </summary>
    private void ReportLanguageChange(object? sender, EventArgs change) => OnLanguageChanged();
}