using Avalonia.Controls;
using Avalonia.Interactivity;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Views;

/// <summary>
/// The New Tab page, shown from an <see cref="INewTabPageViewModel"/>.
/// </summary>
public partial class NewTabPageView : UserControl {
    /// <summary>
    /// Loads the markup in <c>NewTabPageView.axaml</c>.
    /// </summary>
    public NewTabPageView() => InitializeComponent();

    /// <summary>
    /// Chooses the page of the clicked button.
    /// </summary>
    private void OnPageClick(object? sender, RoutedEventArgs click) =>
        ((INewTabPageViewModel)DataContext!).ChoosePageCommand.Execute((PageChoice)((Control)sender!).DataContext!);
}