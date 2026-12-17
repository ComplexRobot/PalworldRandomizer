namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Falls back on a text with the null-coalescing operator at the end of a line.
/// </summary>
public sealed class OperatorTrailingCoalesce {
    /// <summary>
    /// The text, or the fallback when it is null.
    /// </summary>
    public string TextOr(string? text, string fallback) => text ??
        fallback;
}