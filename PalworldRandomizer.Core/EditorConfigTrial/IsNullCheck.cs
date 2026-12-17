namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Tests a value for null by reference equality and by pattern.
/// </summary>
public sealed class IsNullCheck {
    /// <summary>
    /// Whether the value is null, by reference equality.
    /// </summary>
    public bool ByReference(object? value) => ReferenceEquals(value, null);

    /// <summary>
    /// Whether the value is null, by pattern.
    /// </summary>
    public bool ByPattern(object? value) => value is null;
}