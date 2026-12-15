using System.ComponentModel;
using FluentIcons.Common;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// One page that a tab shows. Disposing the page stops it listening to the texts.
/// </summary>
public interface IPageViewModel : INotifyPropertyChanged, IDisposable {
    /// <summary>
    /// The page's name in the current language.
    /// </summary>
    string Title { get; }

    /// <summary>
    /// The page's symbol.
    /// </summary>
    Symbol Symbol { get; }

    /// <summary>
    /// The page of the app that this page shows, or null for the New Tab page.
    /// </summary>
    AppPage? AppPage { get; }

    /// <summary>
    /// The page's navigation history.
    /// </summary>
    INavigationHistory History { get; }
}