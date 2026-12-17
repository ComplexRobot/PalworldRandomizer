namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Compares a comparison with an expected result with and without parentheses.
/// </summary>
public sealed class ParenthesesRelational {
    /// <summary>
    /// Whether the value being below the limit matches the expected answer, with the comparison in parentheses.
    /// </summary>
    public bool Bracketed(int value, int limit, bool expected) => (value < limit) == expected;

    /// <summary>
    /// Whether the value being below the limit matches the expected answer, without parentheses.
    /// </summary>
    public bool Plain(int value, int limit, bool expected) => value < limit == expected;
}