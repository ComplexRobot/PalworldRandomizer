namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Adds one, with and without a space at the end of a block comment line.
/// </summary>
public sealed class TrailingSpaceBlockComment {
    /* Adds one to the value.   
       The block comment line above ends in spaces. */
    /// <summary>
    /// The value plus one.
    /// </summary>
    public int Spaced(int value) => value + 1;

    /* Adds two to the value.
       No line of this block comment ends in a space. */
    /// <summary>
    /// The value plus two.
    /// </summary>
    public int Plain(int value) => value + 2;
}