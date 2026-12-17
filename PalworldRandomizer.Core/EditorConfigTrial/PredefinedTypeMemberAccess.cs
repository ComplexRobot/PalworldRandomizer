namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Reads the largest integer through its framework name and through its keyword.
/// </summary>
public sealed class PredefinedTypeMemberAccess {
    /// <summary>
    /// The distance from the value to the largest integer, read through <c>Int32</c>.
    /// </summary>
    public int Framework(int value) => Int32.MaxValue - value;

    /// <summary>
    /// The distance from the value to the largest integer, read through <c>int</c>.
    /// </summary>
    public int Keyword(int value) => int.MaxValue - value;
}