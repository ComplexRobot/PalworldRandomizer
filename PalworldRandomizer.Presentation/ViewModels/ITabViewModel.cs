using System.ComponentModel;
using FluentIcons.Common;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// One tab of the strip and the page it shows. Disposing the tab disposes its page.
/// </summary>
public interface ITabViewModel : INotifyPropertyChanged, IDisposable {
    /// <summary>
    /// The page the tab shows, which a choice on the New Tab page swaps.
    /// </summary>
    IPageViewModel Page { get; }

    /// <summary>
    /// The title of the tab's page in the current language.
    /// </summary>
    string Title { get; }

    /// <summary>
    /// The symbol of the tab's page.
    /// </summary>
    Symbol Symbol { get; }
}