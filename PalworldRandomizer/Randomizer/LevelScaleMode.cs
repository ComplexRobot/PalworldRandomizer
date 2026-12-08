namespace PalworldRandomizer.Randomizer;

/// <summary>
/// Names of the ways a level multiplier changes a spawn's level range. Each value is an item of the Scale Mode combo
/// box and can be stored in <see cref="FormData.LevelScaleMode"/>.
/// </summary>
public static class LevelScaleMode {
    /// <summary>Multiplies the average level and keeps the width of the range.</summary>
    public static readonly string Average = "Average Level";
    /// <summary>Multiplies the minimum and the maximum level. The form's default.</summary>
    public static readonly string BothLevels = "Full";
    /// <summary>Multiplies only the maximum level.</summary>
    public static readonly string MaxLevel = "Max. Level";
    /// <summary>
    /// Keeps the minimum level when the multiplied average is higher, or the maximum when it is lower, and moves the
    /// other end so the range centers on the multiplied average.
    /// </summary>
    public static readonly string LockExtreme = "Extend Min./Max.";
    /// <summary>
    /// Starts the range at level 1 when the multiplied average is in the lower half of the levels, or ends it at the
    /// level cap otherwise, and moves the other end so the range centers on the multiplied average.
    /// </summary>
    public static readonly string MaxRange = "Maximize Range";
    /// <summary>Multiplies only the minimum level.</summary>
    public static readonly string MinLevel = "Min. Level";
    /// <summary>
    /// Ignores the original levels and uses <see cref="FormData.RandomLevelMin"/> to
    /// <see cref="FormData.RandomLevelMax"/>.
    /// </summary>
    public static readonly string Random = "Random";
}