namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Tests a type with the is operator at the end of a line.
/// </summary>
public sealed class OperatorTrailingIs {
    /// <summary>
    /// True when the value is a text.
    /// </summary>
    public bool IsText(object value) => value is
        string;
}