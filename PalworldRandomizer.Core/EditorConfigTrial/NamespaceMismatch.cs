namespace PalworldRandomizer.Core.Elsewhere;

/// <summary>
/// Adds one, in a namespace that does not match its folder.
/// </summary>
public sealed class NamespaceMismatch {
    /// <summary>
    /// The value plus one.
    /// </summary>
    public int Next(int value) => value + 1;
}