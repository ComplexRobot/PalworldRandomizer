using Avalonia.Controls;
using Avalonia.Controls.Primitives;
using Avalonia.Input;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Views;

/// <summary>
/// The back and forward buttons of a page's history, shown from an <see cref="INavigationHistory"/>.
/// </summary>
public partial class NavigationButtonsView : UserControl {
    /// <summary>
    /// Loads the markup in <c>NavigationButtonsView.axaml</c>.
    /// </summary>
    public NavigationButtonsView() => InitializeComponent();

    /// <summary>
    /// The history the buttons move in.
    /// </summary>
    private INavigationHistory History => (INavigationHistory)DataContext!;

    /// <summary>
    /// Opens the list of the entries behind the current one under the back button.
    /// </summary>
    private void OnBackContextRequested(object? sender, ContextRequestedEventArgs request) =>
        ShowEntries(BackButton, History.EntriesBehind, request);

    /// <summary>
    /// Opens the list of the entries ahead of the current one under the forward button.
    /// </summary>
    private void OnForwardContextRequested(object? sender, ContextRequestedEventArgs request) =>
        ShowEntries(ForwardButton, History.EntriesAhead, request);

    /// <summary>
    /// Opens a list of <paramref name="entries"/> under <paramref name="button"/>, in their order, where a click on an
    /// entry makes it current, and marks <paramref name="request"/> as handled.
    /// </summary>
    private void ShowEntries(Button button, IReadOnlyList<HistoryEntry> entries, ContextRequestedEventArgs request) {
        MenuFlyout list = new() {
            Placement = PlacementMode.BottomEdgeAlignedLeft,
            ItemsSource = entries
                .Select(entry => new MenuItem {
                    Header = entry.Text,
                    Command = History.GoToCommand,
                    CommandParameter = entry
                })
                .ToList()
        };
        FlyoutBase.SetAttachedFlyout(button, list);
        FlyoutBase.ShowAttachedFlyout(button);
        request.Handled = true;
    }
}