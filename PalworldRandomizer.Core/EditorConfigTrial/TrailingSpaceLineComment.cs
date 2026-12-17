namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Adds one, with and without a space at the end of a line comment.
/// </summary>
public sealed class TrailingSpaceLineComment {
    // Adds one to the value.   
    /// <summary>
    /// The value plus one.
    /// </summary>
    public int Spaced(int value) => value + 1;

    // Adds two to the value.
    /// <summary>
    /// The value plus two.
    /// </summary>
    public int Plain(int value) => value + 2;
}