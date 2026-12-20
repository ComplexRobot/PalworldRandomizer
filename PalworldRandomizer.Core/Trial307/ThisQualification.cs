namespace PalworldRandomizer.Core.Trial307;

/// <summary>
/// Plants IDE0003 (.editorconfig L69): a property access qualified with this.
/// </summary>
public sealed class ThisQualification {
    /// <summary>
    /// The current count.
    /// </summary>
    public int Count { get; set; }

    /// <summary>
    /// Returns the count plus one.
    /// </summary>
    /// <returns>The next count.</returns>
    public int Next() => this.Count + 1;
}