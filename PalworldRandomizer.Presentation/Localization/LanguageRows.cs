using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;

namespace PalworldRandomizer.Presentation.Localization;

/// <summary>
/// The rows of the language drop-down, one per language of the language list, with the check mark on the language
/// that <see cref="SetupSettings.Language"/> selects, or on English when no row has that code. A choice writes the
/// code of its language into the setting.
/// </summary>
public sealed class LanguageRows : ILanguageRows {
    /// <summary>
    /// The settings that hold the selected language.
    /// </summary>
    private readonly SetupSettings settings;

    /// <summary>
    /// Makes a row for each language of <paramref name="languages"/>, puts the check mark on the language of
    /// <paramref name="settings"/> and moves it when that language changes.
    /// </summary>
    public LanguageRows(SetupSettings settings, ILanguageList languages) {
        this.settings = settings;
        Rows = [.. languages.Read().Select(choice => new LanguageRow(choice))];
        Current = SelectedRow();
        Current.IsCurrent = true;
        settings.PropertyChanged += (_, change) => {
            if (change.PropertyName == nameof(SetupSettings.Language)) {
                MoveCheckMark();
            }
        };
    }

    /// <inheritdoc/>
    public event EventHandler? CurrentChanged;

    /// <summary>
    /// The rows in the order the language list gives.
    /// </summary>
    public IReadOnlyList<LanguageRow> Rows { get; }

    /// <inheritdoc/>
    IReadOnlyList<ILanguageRow> ILanguageRows.Rows => Rows;

    /// <summary>
    /// The row with the check mark.
    /// </summary>
    public LanguageRow Current { get; private set; }

    /// <summary>
    /// Selects the language of <paramref name="row"/>, which must be one of <see cref="Rows"/>. Throws an
    /// <see cref="InvalidOperationException"/> for any other row.
    /// </summary>
    public void Choose(ILanguageRow row) => Choose(Rows.Single(own => own == row).Choice);

    /// <summary>
    /// Writes the code of <paramref name="choice"/> into <see cref="SetupSettings.Language"/>.
    /// </summary>
    public void Choose(LanguageChoice choice) => settings.Language = choice.Code;

    /// <summary>
    /// The row of the selected language, or the English row when no row has the selected code.
    /// </summary>
    private LanguageRow SelectedRow() => Rows.FirstOrDefault(row => row.Choice.Code == settings.Language)
        ?? Rows.First(row => row.Choice.Code == SetupSettings.English);

    /// <summary>
    /// Moves the check mark to the row of the selected language and raises <see cref="CurrentChanged"/>, unless the
    /// check mark is on that row already.
    /// </summary>
    private void MoveCheckMark() {
        LanguageRow selected = SelectedRow();

        if (selected == Current) {
            return;
        }

        Current.IsCurrent = false;
        selected.IsCurrent = true;
        Current = selected;
        CurrentChanged?.Invoke(this, EventArgs.Empty);
    }
}