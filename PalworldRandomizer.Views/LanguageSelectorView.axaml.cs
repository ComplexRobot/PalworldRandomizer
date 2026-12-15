using Avalonia.Controls;
using Avalonia.Interactivity;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Views;

/// <summary>
/// The language selector, shown from an <see cref="ILanguageSelectorViewModel"/>.
/// </summary>
public partial class LanguageSelectorView : UserControl {
    /// <summary>
    /// Loads the markup in <c>LanguageSelectorView.axaml</c>.
    /// </summary>
    public LanguageSelectorView() => InitializeComponent();

    /// <summary>
    /// Chooses the language that the clicked row's button holds and closes the list.
    /// </summary>
    private void OnChoiceClick(object? sender, RoutedEventArgs click) {
        ((ILanguageSelectorViewModel)DataContext!).ChooseCommand.Execute(((Control)sender!).DataContext);
        LanguageButton.Flyout!.Hide();
    }
}