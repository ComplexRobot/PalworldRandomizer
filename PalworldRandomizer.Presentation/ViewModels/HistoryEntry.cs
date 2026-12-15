namespace PalworldRandomizer.Presentation.ViewModels;

/// <summary>
/// One entry of a page's navigation history, whose text <paramref name="readText"/> reads each time it is asked for,
/// so that a text in the current language follows the language. Two entries with the same text are different
/// entries.
/// </summary>
public sealed class HistoryEntry(Func<string> readText) {
    /// <summary>
    /// An entry whose text is always <paramref name="text"/>.
    /// </summary>
    public HistoryEntry(string text) : this(() => text) {
    }

    /// <summary>
    /// The text that the list of entries to jump to shows for this entry, read now.
    /// </summary>
    public string Text => readText();
}