using CommunityToolkit.Mvvm.ComponentModel;
using FluentIcons.Common;
using PalworldRandomizer.Localization;

namespace PalworldRandomizer.ViewModels;

/// <summary>
/// The base of every page: its title, which follows the language, its symbol, the page of the app it shows if any,
/// and its navigation history.
/// </summary>
public abstract class PageViewModel : ObservableObject, IPageViewModel {
    /// <summary>
    /// The key of the page's name text.
    /// </summary>
    private string NameKey { get; }

    /// <summary>
    /// Takes the page's name from the text <paramref name="nameKey"/> of <paramref name="texts"/> and starts its
    /// history with an entry of that name.
    /// </summary>
    protected PageViewModel(ITexts texts, string nameKey, Symbol symbol, AppPage? appPage) {
        Texts = texts;
        NameKey = nameKey;
        Symbol = symbol;
        AppPage = appPage;
        History = new NavigationHistory(new(texts[nameKey]));
        texts.PropertyChanged += (_, _) => OnLanguageChanged();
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
    protected ITexts Texts { get; }

    /// <summary>
    /// Reports the values that depend on the language once the language has changed.
    /// </summary>
    protected virtual void OnLanguageChanged() => OnPropertyChanged(nameof(Title));
}