using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// The tab strip. <see cref="TreeRenderer{TDrawn}"/> draws <see cref="Leading"/> and <see cref="Trailing"/>, and an
/// entry with the content of each entry of <see cref="Strip"/>, in the strip's order, marked when
/// <see cref="ITabStrip.IsSelected"/> names it. A UI puts the two contents at the two ends of the first row and each
/// drawn entry at its entry's place, and reports the pointer's presses, moves and releases in the strip to
/// <see cref="Strip"/>, except a press that a button inside the strip takes. A choice of an entry without the pointer
/// goes to <see cref="Choose"/>. The strip announces a change of its entries, its selected tab or its places with
/// <see cref="ITabStrip.Changed"/>.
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

    /// <summary>
    /// Has <see cref="Strip"/> choose the entry that shows <paramref name="content"/>, and does nothing when that entry
    /// has left the strip.
    /// </summary>
    public void Choose(Element content) {
        if (Strip.Entries.FirstOrDefault(entry => ContentOf(entry) == content) is { } chosen) {
            Strip.Choose(chosen);
        }
    }
}