using System.Windows.Input;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The entries of one page's history in their order and the current one. Starts with <paramref name="first"/> as its
/// only entry.
/// </summary>
public sealed partial class NavigationHistory(HistoryEntry first) : ObservableObject, INavigationHistory {
    /// <summary>
    /// The entries, oldest first.
    /// </summary>
    private readonly List<HistoryEntry> entries = [first];

    /// <summary>
    /// The position of the current entry in <see cref="entries"/>.
    /// </summary>
    private int currentIndex;

    /// <inheritdoc/>
    public HistoryEntry Current => entries[currentIndex];

    /// <inheritdoc/>
    public IReadOnlyList<HistoryEntry> EntriesBehind => [.. entries.Take(currentIndex).Reverse()];

    /// <inheritdoc/>
    public IReadOnlyList<HistoryEntry> EntriesAhead => [.. entries.Skip(currentIndex + 1)];

    /// <inheritdoc/>
    public bool CanGoBack => currentIndex > 0;

    /// <inheritdoc/>
    public bool CanGoForward => currentIndex < entries.Count - 1;

    /// <inheritdoc/>
    public bool HasMoreThanOneEntry => entries.Count > 1;

    /// <inheritdoc/>
    ICommand INavigationHistory.GoBackCommand => GoBackCommand;

    /// <inheritdoc/>
    ICommand INavigationHistory.GoForwardCommand => GoForwardCommand;

    /// <inheritdoc/>
    ICommand INavigationHistory.GoToCommand => GoToCommand;

    /// <inheritdoc/>
    public void Add(HistoryEntry entry) {
        entries.RemoveRange(currentIndex + 1, entries.Count - currentIndex - 1);
        entries.Add(entry);
        MoveTo(entries.Count - 1);
    }

    /// <summary>
    /// Makes the entry before the current one current, when there is one.
    /// </summary>
    [RelayCommand(CanExecute = nameof(CanGoBack))]
    private void GoBack() {
        if (CanGoBack) {
            MoveTo(currentIndex - 1);
        }
    }

    /// <summary>
    /// Makes the entry after the current one current, when there is one.
    /// </summary>
    [RelayCommand(CanExecute = nameof(CanGoForward))]
    private void GoForward() {
        if (CanGoForward) {
            MoveTo(currentIndex + 1);
        }
    }

    /// <summary>
    /// Makes <paramref name="entry"/> current. Does nothing when the history no longer holds it.
    /// </summary>
    [RelayCommand]
    private void GoTo(HistoryEntry entry) {
        int index = entries.IndexOf(entry);

        if (index >= 0) {
            MoveTo(index);
        }
    }

    /// <summary>
    /// Makes the entry at <paramref name="index"/> current and reports every value that follows from it.
    /// </summary>
    private void MoveTo(int index) {
        currentIndex = index;
        OnPropertyChanged(nameof(Current));
        OnPropertyChanged(nameof(EntriesBehind));
        OnPropertyChanged(nameof(EntriesAhead));
        OnPropertyChanged(nameof(CanGoBack));
        OnPropertyChanged(nameof(CanGoForward));
        OnPropertyChanged(nameof(HasMoreThanOneEntry));
        GoBackCommand.NotifyCanExecuteChanged();
        GoForwardCommand.NotifyCanExecuteChanged();
    }
}