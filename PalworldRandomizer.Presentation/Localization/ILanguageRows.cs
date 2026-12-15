namespace PalworldRandomizer.Presentation.Localization;

/// <summary>
/// The rows of the language drop-down and the choice of one.
/// </summary>
public interface ILanguageRows {
    /// <summary>
    /// Raised when the check mark moves to another row.
    /// </summary>
    event EventHandler? CurrentChanged;

    /// <summary>
    /// The rows in the order the language list gives.
    /// </summary>
    IReadOnlyList<ILanguageRow> Rows { get; }

    /// <summary>
    /// Selects the language of <paramref name="row"/>.
    /// </summary>
    void Choose(ILanguageRow row);
}