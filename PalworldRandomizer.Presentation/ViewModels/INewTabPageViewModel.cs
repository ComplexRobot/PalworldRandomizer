using CommunityToolkit.Mvvm.Input;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The New Tab page: a search box and the pages of the app whose name holds the searched text.
/// </summary>
public interface INewTabPageViewModel : IPageViewModel {
    /// <summary>
    /// The text in the search box.
    /// </summary>
    string SearchText { get; set; }

    /// <summary>
    /// The pages of the app whose name in the current language holds <see cref="SearchText"/>, ignoring case, in the
    /// order of <see cref="AppPage.All"/>.
    /// </summary>
    IReadOnlyList<PageChoice> MatchingPages { get; }

    /// <summary>
    /// Whether no page of the app matches <see cref="SearchText"/>.
    /// </summary>
    bool NoPageMatches { get; }

    /// <summary>
    /// Announces the page given as the one the user chose.
    /// </summary>
    IRelayCommand<PageChoice> ChoosePageCommand { get; }
}