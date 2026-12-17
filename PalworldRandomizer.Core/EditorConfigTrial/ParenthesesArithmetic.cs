namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Multiplies and adds with and without parentheses around the product.
/// </summary>
public sealed class ParenthesesArithmetic {
    /// <summary>
    /// The product of the first two plus the third, with the product in parentheses.
    /// </summary>
    public int Bracketed(int first, int second, int third) => (first * second) + third;

    /// <summary>
    /// The product of the first two plus the third, without parentheses.
    /// </summary>
    public int Plain(int first, int second, int third) => first * second + third;
}