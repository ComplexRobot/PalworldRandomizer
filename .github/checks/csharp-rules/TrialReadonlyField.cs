/// <summary>
/// Holds one field that is never reassigned without readonly.
/// </summary>
internal sealed class TrialReadonlyField(int start) {
    /// <summary>
    /// The start given at construction, not marked readonly.
    /// </summary>
    private int _writable = start;

    /// <summary>
    /// The field plus one.
    /// </summary>
    public int Next() => _writable + 1;
}