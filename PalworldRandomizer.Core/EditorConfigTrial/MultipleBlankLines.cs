namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Adds one and two with two empty lines between the members and one.
/// </summary>
public sealed class MultipleBlankLines {
    /// <summary>
    /// The value plus one.
    /// </summary>
    public int First(int value) => value + 1;


    /// <summary>
    /// The value plus two.
    /// </summary>
    public int Second(int value) => value + 2;

    /// <summary>
    /// The value plus three.
    /// </summary>
    public int Third(int value) => value + 3;
}