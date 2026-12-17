namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Adds one, documented with and without a space at the end of a documentation comment line.
/// </summary>
public sealed class TrailingSpaceDocComment {
    /// <summary>   
    /// The value plus one.
    /// </summary>
    public int Spaced(int value) => value + 1;

    /// <summary>
    /// The value plus two.
    /// </summary>
    public int Plain(int value) => value + 2;
}