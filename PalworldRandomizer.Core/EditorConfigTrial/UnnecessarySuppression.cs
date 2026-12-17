#pragma warning disable CS0162

namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Adds one in a file that disables a warning no line of it raises.
/// </summary>
public sealed class UnnecessarySuppression {
    /// <summary>
    /// The value plus one.
    /// </summary>
    public int Next(int value) => value + 1;
}