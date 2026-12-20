namespace PalworldRandomizer.Core.ReviewTrial;

using System.Buffers;

/// <summary>
/// A using directive inside the namespace.
/// </summary>
public static class UsingPlacementTrial {
    /// <summary>
    /// The shared array pool.
    /// </summary>
    public static ArrayPool<int> Pool => ArrayPool<int>.Shared;
}