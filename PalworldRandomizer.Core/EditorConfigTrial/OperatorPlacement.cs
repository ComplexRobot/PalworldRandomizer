namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Adds two values wrapped with the operator at the end and at the start of a line.
/// </summary>
public sealed class OperatorPlacement {
    /// <summary>
    /// The sum, wrapped after the operator.
    /// </summary>
    public int TrailingOperator(int first, int second) => first +
        second;

    /// <summary>
    /// The sum, wrapped before the operator.
    /// </summary>
    public int LeadingOperator(int first, int second) => first
        + second;
}