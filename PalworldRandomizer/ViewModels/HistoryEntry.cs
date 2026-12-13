namespace PalworldRandomizer.ViewModels;

/// <summary>
/// One entry of a page's navigation history. Two entries with the same text are different entries.
/// </summary>
public sealed class HistoryEntry(string text) {
    /// <summary>
    /// The text that the list of entries to jump to shows for this entry.
    /// </summary>
    public string Text { get; } = text;
}