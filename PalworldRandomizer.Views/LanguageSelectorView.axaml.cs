using Avalonia.Controls;
using Avalonia.Interactivity;
using PalworldRandomizer.Localization;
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
    /// Chooses the language of the clicked row and closes the list.
    /// </summary>
    private void OnChoiceClick(object? sender, RoutedEventArgs click) {
        var choice = (LanguageChoice)((Control)sender!).DataContext!;
        ((ILanguageSelectorViewModel)DataContext!).ChooseCommand.Execute(choice);
        LanguageButton.Flyout!.Hide();
    }
}