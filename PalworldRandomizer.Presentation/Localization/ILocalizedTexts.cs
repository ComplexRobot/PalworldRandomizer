namespace PalworldRandomizer.Presentation.Localization;

/// <summary>
/// The interface texts in the selected language, for a UI.
/// </summary>
public interface ILocalizedTexts {
    /// <summary>
    /// Raised when the selected language changes, after which every text may differ.
    /// </summary>
    event EventHandler? LanguageChanged;

    /// <summary>
    /// The text of <paramref name="key"/> in the selected language, or the English text when that language lacks it.
    /// </summary>
    string this[string key] { get; }
}