using System.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using PalworldRandomizer.Localization;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The language selector: the languages it offers, the current one and the choice of another.
/// </summary>
public interface ILanguageSelectorViewModel : INotifyPropertyChanged {
    /// <summary>
    /// Every language the selector offers, in the order it lists them.
    /// </summary>
    IReadOnlyList<LanguageChoice> Choices { get; }

    /// <summary>
    /// The choice of the selected language, or the English choice when no choice has the selected code.
    /// </summary>
    LanguageChoice CurrentChoice { get; }

    /// <summary>
    /// Selects the language of the choice given.
    /// </summary>
    IRelayCommand<LanguageChoice> ChooseCommand { get; }
}