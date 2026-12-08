namespace PalworldRandomizer.Randomizer;

/// <summary>
/// Names of the ways an area's spawn weights are scaled down when their sum is larger than <see cref="int.MaxValue"/>.
/// Each value is an item of the Int Overflow Fix combo box and can be stored in <see cref="FormData.OverflowFixMode"/>.
/// Areas whose type's night-only setting is off, and areas that had their vanilla groups added (Add To Vanilla),
/// always scale all entries.
/// </summary>
public static class OverflowFixMode {
    /// <summary>Scales every entry of the area by the same factor.</summary>
    public static readonly string ScaleAll = "Scale All";
    /// <summary>
    /// Scales only the night-only entries when the day entries leave room for them, otherwise every entry.
    /// </summary>
    public static readonly string ScaleNightOnly = "Scale Night-Only";
    /// <summary>
    /// Divides the day entries by their smallest weight first, then scales every entry if the sum is still too large.
    /// The form's default.
    /// </summary>
    public static readonly string Dynamic = "Dynamic (Multi-Pass)";
}