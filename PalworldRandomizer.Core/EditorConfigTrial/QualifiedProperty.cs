namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Reads one property with and without <c>this.</c>.
/// </summary>
public sealed class QualifiedProperty(int count) {
    /// <summary>
    /// The count given at construction.
    /// </summary>
    public int Count { get; } = count;

    /// <summary>
    /// The count, read through <c>this.</c>.
    /// </summary>
    public int Qualified() => this.Count;

    /// <summary>
    /// The count, read without <c>this.</c>.
    /// </summary>
    public int Unqualified() => Count;
}