using System.ComponentModel;

namespace PalworldRandomizer.Presentation.Localization;

/// <summary>
/// One row of the language drop-down. Reports a change of <see cref="IsCurrent"/>.
/// </summary>
public interface ILanguageRow : INotifyPropertyChanged {
    /// <summary>
    /// The name of the language, written in that language.
    /// </summary>
    string Name { get; }

    /// <summary>
    /// The two-letter code of the country whose flag stands for the language.
    /// </summary>
    string CountryCode { get; }

    /// <summary>
    /// Whether the language is the selected one, which the row marks with a check mark.
    /// </summary>
    bool IsCurrent { get; }
}