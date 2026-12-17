namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Reads one field with and without <c>this.</c>.
/// </summary>
public sealed class QualifiedField(int count) {
    /// <summary>
    /// The count given at construction.
    /// </summary>
    private readonly int _count = count;

    /// <summary>
    /// The count, read through <c>this.</c>.
    /// </summary>
    public int Qualified() => this._count;

    /// <summary>
    /// The count, read without <c>this.</c>.
    /// </summary>
    public int Unqualified() => _count;
}