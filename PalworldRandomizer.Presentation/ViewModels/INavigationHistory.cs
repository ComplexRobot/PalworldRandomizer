using System.ComponentModel;
using CommunityToolkit.Mvvm.Input;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The entries of one page's history and the current one, which back and forward move between.
/// </summary>
public interface INavigationHistory : INotifyPropertyChanged {
    /// <summary>
    /// The entry the page shows now.
    /// </summary>
    HistoryEntry Current { get; }

    /// <summary>
    /// The entries before the current one, nearest first.
    /// </summary>
    IReadOnlyList<HistoryEntry> EntriesBehind { get; }

    /// <summary>
    /// The entries after the current one, nearest first.
    /// </summary>
    IReadOnlyList<HistoryEntry> EntriesAhead { get; }

    /// <summary>
    /// Whether an entry lies before the current one.
    /// </summary>
    bool CanGoBack { get; }

    /// <summary>
    /// Whether an entry lies after the current one.
    /// </summary>
    bool CanGoForward { get; }

    /// <summary>
    /// Whether the history holds more than one entry, which is when the back and forward buttons show.
    /// </summary>
    bool HasMoreThanOneEntry { get; }

    /// <summary>
    /// Makes the entry before the current one current.
    /// </summary>
    IRelayCommand GoBackCommand { get; }

    /// <summary>
    /// Makes the entry after the current one current.
    /// </summary>
    IRelayCommand GoForwardCommand { get; }

    /// <summary>
    /// Makes the entry given current, and does nothing when the history no longer holds it.
    /// </summary>
    IRelayCommand<HistoryEntry> GoToCommand { get; }

    /// <summary>
    /// Puts <paramref name="entry"/> right after the current entry, drops the entries that were after it and makes
    /// <paramref name="entry"/> current.
    /// </summary>
    void Add(HistoryEntry entry);
}