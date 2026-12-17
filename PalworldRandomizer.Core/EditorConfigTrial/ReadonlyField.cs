namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Holds one field that is never reassigned without readonly and one with it.
/// </summary>
public sealed class ReadonlyField(int start) {
    /// <summary>
    /// The start given at construction, not marked readonly.
    /// </summary>
    private int _writable = start;

    /// <summary>
    /// The start given at construction, marked readonly.
    /// </summary>
    private readonly int _fixed = start;

    /// <summary>
    /// The sum of both fields.
    /// </summary>
    public int Sum() => _writable + _fixed;
}