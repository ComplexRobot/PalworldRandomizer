namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Removes a value from a list, dropping the result with and without a discard.
/// </summary>
public sealed class UnusedExpressionValue {
    /// <summary>
    /// The count left after removing zero, with the result of the removal dropped.
    /// </summary>
    public int Dropped(List<int> values) {
        values.Remove(0);
        return values.Count;
    }

    /// <summary>
    /// The count left after removing zero, with the result of the removal discarded.
    /// </summary>
    public int Discarded(List<int> values) {
        _ = values.Remove(0);
        return values.Count;
    }
}