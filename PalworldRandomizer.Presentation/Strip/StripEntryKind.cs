namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// The kinds of entry in the tab strip.
/// </summary>
public enum StripEntryKind {
    /// <summary>
    /// A tab, which shows its page's symbol, its title and its close button.
    /// </summary>
    Tab,

    /// <summary>
    /// The Undo item that a closed tab leaves in its place for a while.
    /// </summary>
    ClosedTab,

    /// <summary>
    /// The plus after the last tab, which adds a tab.
    /// </summary>
    Plus,
}