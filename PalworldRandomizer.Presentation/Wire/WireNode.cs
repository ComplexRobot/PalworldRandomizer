namespace PalworldRandomizer.Presentation.Wire;

/// <summary>
/// A node that a renderer draws, named in the updates by its number.
/// </summary>
/// <param name="number">The number of the node, higher than that of every node made before it.</param>
internal sealed class WireNode(int number) {
    /// <summary>
    /// The number of the node.
    /// </summary>
    public int Number { get; } = number;
}