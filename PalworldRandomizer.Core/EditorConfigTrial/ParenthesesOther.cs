namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Reads a length with and without parentheses around the text.
/// </summary>
public sealed class ParenthesesOther {
    /// <summary>
    /// The length of the text, with the text in parentheses.
    /// </summary>
    public int Bracketed(string text) => (text).Length;

    /// <summary>
    /// The length of the text, without parentheses.
    /// </summary>
    public int Plain(string text) => text.Length;
}