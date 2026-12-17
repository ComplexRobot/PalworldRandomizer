using System.Windows.Input;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using FluentIcons.Common;
using PalworldRandomizer.Presentation.Localization;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The New Tab page in the language of <paramref name="texts"/>. It offers the pages of the app whose name holds the
/// searched text and announces the one the user chooses.
/// </summary>
public sealed partial class NewTabPageViewModel(ILocalizedTexts texts)
    : PageViewModel(texts, _nameKey, Symbol.Grid, null), INewTabPageViewModel {
    /// <summary>
    /// The key of the New Tab page's name text.
    /// </summary>
    private const string _nameKey = "NewTabPageName";

    /// <summary>
    /// Announces the page the user chose.
    /// </summary>
    public event EventHandler<PageChoice>? PageChosen;

    /// <inheritdoc/>
    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(MatchingPages))]
    [NotifyPropertyChangedFor(nameof(NoPageMatches))]
    public partial string SearchText { get; set; } = string.Empty;

    /// <inheritdoc/>
    public IReadOnlyList<PageChoice> MatchingPages => [.. AppPage.All
        .Select(Choice)
        .Where(choice => choice.Name.Contains(SearchText, StringComparison.OrdinalIgnoreCase))];

    /// <inheritdoc/>
    public bool NoPageMatches => MatchingPages.Count == 0;

    /// <inheritdoc/>
    ICommand INewTabPageViewModel.ChoosePageCommand => ChoosePageCommand;

    /// <inheritdoc/>
    protected override void OnLanguageChanged() {
        base.OnLanguageChanged();
        OnPropertyChanged(nameof(MatchingPages));
        OnPropertyChanged(nameof(NoPageMatches));
    }

    /// <summary>
    /// Raises <see cref="PageChosen"/> for <paramref name="choice"/>.
    /// </summary>
    [RelayCommand]
    private void ChoosePage(PageChoice choice) => PageChosen?.Invoke(this, choice);

    /// <summary>
    /// The choice that offers <paramref name="page"/>, with its texts in the current language.
    /// </summary>
    private PageChoice Choice(AppPage page) =>
        new(page, Texts[page.NameKey], Texts[page.DescriptionKey], page.Symbol);
}