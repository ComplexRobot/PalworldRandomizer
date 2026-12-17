using System.Windows.Input;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Localization;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The language selector, which shows the rows of <see cref="LanguageRows"/> with the check mark on the language that
/// <see cref="SetupSettings.Language"/> selects, and writes the code of a chosen language into it.
/// </summary>
public sealed partial class LanguageSelectorViewModel : ObservableObject, ILanguageSelectorViewModel {
    /// <summary>
    /// The rows of the languages, which hold the check mark and write a choice into the settings.
    /// </summary>
    private readonly LanguageRows _languageRows;

    /// <summary>
    /// Offers the languages of <paramref name="languages"/> and follows the language of <paramref name="settings"/>.
    /// </summary>
    public LanguageSelectorViewModel(SetupSettings settings, ILanguageList languages) {
        _languageRows = new(settings, languages);
        _languageRows.CurrentChanged += (_, _) => OnPropertyChanged(nameof(CurrentChoice));
    }

    /// <inheritdoc/>
    public IReadOnlyList<LanguageRow> Rows => _languageRows.Rows;

    /// <inheritdoc/>
    public LanguageChoice CurrentChoice => _languageRows.Current.Choice;

    /// <inheritdoc/>
    ICommand ILanguageSelectorViewModel.ChooseCommand => ChooseCommand;

    /// <summary>
    /// Selects the language of <paramref name="choice"/>.
    /// </summary>
    [RelayCommand]
    private void Choose(LanguageChoice choice) => _languageRows.Choose(choice);
}