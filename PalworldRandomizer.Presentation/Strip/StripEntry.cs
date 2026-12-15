using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Strip;

/// <summary>
/// One entry of the tab strip: its kind and the tab or the Undo item it stands for.
/// </summary>
public sealed class StripEntry(StripEntryKind kind, ITabViewModel? tab, IClosedTabViewModel? closedTab) {
    /// <summary>
    /// The kind of the entry.
    /// </summary>
    public StripEntryKind Kind { get; } = kind;

    /// <summary>
    /// The tab of an entry of the kind <see cref="StripEntryKind.Tab"/>, or null for the other kinds.
    /// </summary>
    public ITabViewModel? Tab { get; } = tab;

    /// <summary>
    /// The Undo item of an entry of the kind <see cref="StripEntryKind.ClosedTab"/>, or null for the other kinds.
    /// </summary>
    public IClosedTabViewModel? ClosedTab { get; } = closedTab;
}