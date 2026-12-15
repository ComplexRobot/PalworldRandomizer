using System.Windows.Input;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using PalworldRandomizer.Localization;
using PalworldRandomizer.Settings;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The language selector, which shows the language that <see cref="SetupSettings.Language"/> selects and writes the
/// code of a chosen language into it.
/// </summary>
public sealed partial class LanguageSelectorViewModel : ObservableObject, ILanguageSelectorViewModel {
    /// <summary>
    /// The settings that hold the selected language.
    /// </summary>
    private readonly SetupSettings settings;

    /// <summary>
    /// Offers the languages of <paramref name="languages"/> and follows the language of <paramref name="settings"/>.
    /// </summary>
    public LanguageSelectorViewModel(SetupSettings settings, ILanguageList languages) {
        this.settings = settings;
        Choices = languages.Read();
        settings.PropertyChanged += (_, change) => {
            if (change.PropertyName == nameof(SetupSettings.Language)) {
                OnPropertyChanged(nameof(CurrentChoice));
            }
        };
    }

    /// <inheritdoc/>
    public IReadOnlyList<LanguageChoice> Choices { get; }

    /// <inheritdoc/>
    public LanguageChoice CurrentChoice => Choices.FirstOrDefault(choice => choice.Code == settings.Language)
        ?? Choices.First(choice => choice.Code == SetupSettings.English);

    /// <inheritdoc/>
    ICommand ILanguageSelectorViewModel.ChooseCommand => ChooseCommand;

    /// <summary>
    /// Writes the code of <paramref name="choice"/> into <see cref="SetupSettings.Language"/>.
    /// </summary>
    [RelayCommand]
    private void Choose(LanguageChoice choice) => settings.Language = choice.Code;
}