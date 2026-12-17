namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Adds two values wrapped with the operator at the start of a line.
/// </summary>
public sealed class OperatorLeading {
    /// <summary>
    /// The sum, wrapped before the operator.
    /// </summary>
    public int Sum(int first, int second) => first
        + second;
}