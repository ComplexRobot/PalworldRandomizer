using System.ComponentModel;
using System.Windows.Input;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Presentation.Localization;

namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// The language selector: a row per language it offers, each saying whether it is the current one, the current
/// language and the choice of another.
/// </summary>
public interface ILanguageSelectorViewModel : INotifyPropertyChanged {
    /// <summary>
    /// The row of every language the selector offers, in the order it lists them.
    /// </summary>
    IReadOnlyList<LanguageRow> Rows { get; }

    /// <summary>
    /// The choice of the selected language, or the English choice when no choice has the selected code.
    /// </summary>
    LanguageChoice CurrentChoice { get; }

    /// <summary>
    /// Selects the language of the choice given.
    /// </summary>
    ICommand ChooseCommand { get; }
}