using PalworldRandomizer.Presentation.Strip;

namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// A tab strip that a renderer draws: the drawn strip, the strip's model and the drawn entries that the renderer shows
/// in it, each with the entry of the model that it shows.
/// </summary>
/// <param name="node">The drawn strip.</param>
/// <param name="strip">The model of the tab strip.</param>
internal sealed class WireStrip(WireNode node, ITabStrip strip) {
    /// <summary>
    /// The entries of the model with the drawn entry of each, in the order in which the renderer shows them.
    /// </summary>
    private IReadOnlyList<(StripEntry Entry, WireNode Node)> _entries = [];

    /// <summary>
    /// The model of the tab strip.
    /// </summary>
    public ITabStrip Strip { get; } = strip;

    /// <summary>
    /// Takes <paramref name="nodes"/>, the drawn entries that the renderer shows from now on, in the order of the
    /// entries of the model.
    /// </summary>
    public void ShowEntries(IReadOnlyList<WireNode> nodes) => _entries = [.. Strip.Entries.Zip(nodes)];

    /// <summary>
    /// Writes to <paramref name="writer"/> the places of the drawn entries for the last measurement of the model, the
    /// height of the strip and the left side of its trailing node. A place of an entry that the renderer does not show
    /// yet is left out, since the renderer has no node to move there.
    /// </summary>
    public void WritePlaces(UpdateWriter writer) {
        var nodes = _entries.ToDictionary(static pair => pair.Entry, static pair => pair.Node);
        writer.SetPlaces(node.Number, [.. Strip.Places.Where(place => nodes.ContainsKey(place.Entry)).Select(place =>
            new NodePlace(nodes[place.Entry].Number, place.Left, place.Top, place.Width, place.Height))],
            Strip.Height, Strip.TrailingLeft);
    }

    /// <summary>
    /// Hands the model <paramref name="measurement"/>, what the renderer measured of the drawn entries in the order in
    /// which it shows them. Drops a measurement of other entries or of another order, which the renderer took before it
    /// showed the entries that it shows now; it measures again once it shows them.
    /// </summary>
    public void Measure(MeasuredStrip measurement) {
        if (!measurement.Entries.Select(static entry => entry.Node)
            .SequenceEqual(_entries.Select(static pair => pair.Node.Number))) {
            return;
        }

        Strip.Measure(new(measurement.Width,
            [.. measurement.Entries.Select(static entry => new EntrySize(entry.Width, entry.Height))],
            measurement.WindowButtonsLeft, measurement.WindowButtonsRight, measurement.LeadingWidth,
            measurement.TrailingWidth));
    }
}