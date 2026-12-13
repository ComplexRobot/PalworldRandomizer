using System.ComponentModel;
using CommunityToolkit.Mvvm.ComponentModel;
using FluentIcons.Common;

namespace PalworldRandomizer.ViewModels;

/// <summary>
/// One tab of the strip. Its title and symbol follow its page, and its title follows the language.
/// </summary>
public sealed class TabViewModel : ObservableObject, ITabViewModel {
    /// <summary>
    /// The page the tab shows.
    /// </summary>
    private IPageViewModel page;

    /// <summary>
    /// Shows <paramref name="page"/> in the new tab.
    /// </summary>
    public TabViewModel(IPageViewModel page) {
        this.page = page;
        page.PropertyChanged += ForwardTitleChange;
    }

    /// <inheritdoc cref="ITabViewModel.Page"/>
    public IPageViewModel Page {
        get => page;
        set {
            page.PropertyChanged -= ForwardTitleChange;
            page = value;
            page.PropertyChanged += ForwardTitleChange;
            OnPropertyChanged();
            OnPropertyChanged(nameof(Title));
            OnPropertyChanged(nameof(Symbol));
        }
    }

    /// <inheritdoc/>
    public string Title => page.Title;

    /// <inheritdoc/>
    public Symbol Symbol => page.Symbol;

    /// <summary>
    /// Reports a change of the title when the page reports a change of its own.
    /// </summary>
    private void ForwardTitleChange(object? sender, PropertyChangedEventArgs change) {
        if (change.PropertyName == nameof(IPageViewModel.Title)) {
            OnPropertyChanged(nameof(Title));
        }
    }
}