namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Adds one with and without spaces after the code on its line.
/// </summary>
public sealed class TrailingSpaceCode {
    /// <summary>
    /// The value plus one.
    /// </summary>
    public int Spaced(int value) => value + 1;   

    /// <summary>
    /// The value plus two.
    /// </summary>
    public int Plain(int value) => value + 2;
}