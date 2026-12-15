using CommunityToolkit.Mvvm.ComponentModel;
using PalworldRandomizer.Core.Localization;

namespace PalworldRandomizer.Presentation.Localization;

/// <summary>
/// The row of one language in the language drop-down.
/// </summary>
public sealed class LanguageRow(LanguageChoice choice) : ObservableObject, ILanguageRow {
    /// <summary>
    /// The language of the row.
    /// </summary>
    public LanguageChoice Choice { get; } = choice;

    /// <inheritdoc/>
    public string Name => Choice.Name;

    /// <inheritdoc/>
    public string CountryCode => Choice.CountryCode;

    /// <inheritdoc/>
    public bool IsCurrent { get; internal set => SetProperty(ref field, value); }
}