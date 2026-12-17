namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Joins two conditions with the operator on a line of its own.
/// </summary>
public sealed class OperatorOwnLine {
    /// <summary>
    /// True when both values are positive.
    /// </summary>
    public bool BothPositive(int first, int second) => first > 0
        &&
        second > 0;
}