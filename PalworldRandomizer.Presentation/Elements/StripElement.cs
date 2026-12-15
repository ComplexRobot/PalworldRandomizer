using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// The tab strip. A UI draws the content of each entry of <see cref="Strip"/> at the entry's place, marks the entry
/// whose tab is the strip's selected tab, draws <see cref="Leading"/> and <see cref="Trailing"/> at the two ends of
/// the first row, and reports the pointer's acts in the strip to <see cref="Strip"/>. A press of the left button on a
/// button inside an entry's content goes to <see cref="ITabStrip.PressCloseButton"/>. The strip announces a change of
/// its entries, its selected tab or its places with <see cref="ITabStrip.Changed"/>.
/// </summary>
/// <param name="strip">The strip whose entries the element shows.</param>
/// <param name="entryContent">Gives the content of an entry, the same element each time for the same entry.</param>
public sealed class StripElement(ITabStrip strip, Func<StripEntry, Element> entryContent) : Element {
    /// <summary>
    /// The strip whose entries the element shows, and which takes the pointer's acts.
    /// </summary>
    public ITabStrip Strip { get; } = strip;

    /// <summary>
    /// What the strip shows before the first tab, in the first row.
    /// </summary>
    public required Element Leading { get; init; }

    /// <summary>
    /// What the strip shows at the right end of the first row.
    /// </summary>
    public required Element Trailing { get; init; }

    /// <summary>
    /// The content of <paramref name="entry"/>, one of the entries of <see cref="Strip"/>.
    /// </summary>
    public Element ContentOf(StripEntry entry) => entryContent(entry);
}