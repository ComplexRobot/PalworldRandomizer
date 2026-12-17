using System.ComponentModel;
using CommunityToolkit.Mvvm.ComponentModel;
using FluentIcons.Common;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// One tab of the strip. Its title and symbol follow its page, and its title follows the language. The tab owns its
/// page: it disposes a page it replaces, and its own disposal disposes the page it shows.
/// </summary>
public sealed class TabViewModel : ObservableObject, ITabViewModel {
    /// <summary>
    /// The page the tab shows.
    /// </summary>
    private IPageViewModel _page;

    /// <summary>
    /// Shows <paramref name="page"/> in the new tab.
    /// </summary>
    public TabViewModel(IPageViewModel page) {
        _page = page;
        page.PropertyChanged += ForwardTitleChange;
    }

    /// <summary>
    /// The page the tab shows. Setting it disposes the page it replaces.
    /// </summary>
    public IPageViewModel Page {
        get => _page;
        set {
            _page.PropertyChanged -= ForwardTitleChange;
            _page.Dispose();
            _page = value;
            _page.PropertyChanged += ForwardTitleChange;
            OnPropertyChanged();
            OnPropertyChanged(nameof(Title));
            OnPropertyChanged(nameof(Symbol));
        }
    }

    /// <inheritdoc/>
    public string Title => _page.Title;

    /// <inheritdoc/>
    public Symbol Symbol => _page.Symbol;

    /// <summary>
    /// Disposes the page the tab shows.
    /// </summary>
    public void Dispose() => _page.Dispose();

    /// <summary>
    /// Reports a change of the title when the page reports a change of its own.
    /// </summary>
    private void ForwardTitleChange(object? sender, PropertyChangedEventArgs change) {
        if (change.PropertyName == nameof(IPageViewModel.Title)) {
            OnPropertyChanged(nameof(Title));
        }
    }
}