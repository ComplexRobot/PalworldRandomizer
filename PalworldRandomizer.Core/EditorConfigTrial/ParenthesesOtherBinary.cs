namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Combines three flags with and without parentheses around the conjunction.
/// </summary>
public sealed class ParenthesesOtherBinary {
    /// <summary>
    /// Whether the first two flags or the third are set, with the conjunction in parentheses.
    /// </summary>
    public bool Bracketed(bool first, bool second, bool third) => (first && second) || third;

    /// <summary>
    /// Whether the first two flags or the third are set, without parentheses.
    /// </summary>
    public bool Plain(bool first, bool second, bool third) => first && second || third;
}