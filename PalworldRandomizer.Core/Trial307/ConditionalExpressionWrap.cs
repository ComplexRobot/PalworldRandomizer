namespace PalworldRandomizer.Core.Trial307;

/// <summary>
/// Plants IDE2005 (.editorconfig L186): line breaks after the question mark and colon of a conditional expression.
/// </summary>
public static class ConditionalExpressionWrap {
    /// <summary>
    /// Returns 1 when <paramref name="first"/> is true, else 2.
    /// </summary>
    /// <param name="first">Whether to pick the first number.</param>
    /// <returns>The picked number.</returns>
    public static int Pick(bool first) =>
        first ?
            1 :
            2;
}