using System.ComponentModel;

namespace PalworldRandomizer.Localization;

/// <summary>
/// The interface texts in the selected language. Reports a change of the property <c>Item</c> when the language
/// changes.
/// </summary>
public interface ITexts : INotifyPropertyChanged {
    /// <summary>
    /// The text of <paramref name="key"/> in the selected language, or the English text when that language lacks it.
    /// </summary>
    string this[string key] { get; }
}