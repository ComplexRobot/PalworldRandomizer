namespace PalworldRandomizer.Core.Localization;

/// <summary>
/// The interface texts in the selected language.
/// </summary>
public interface ITexts {
    /// <summary>
    /// Raised when the selected language changes, after which every text may differ.
    /// </summary>
    event EventHandler? LanguageChanged;

    /// <summary>
    /// The text of <paramref name="key"/> in the selected language, or the English text when that language lacks it.
    /// </summary>
    string this[string key] { get; }
}