namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Holds operators at line ends only inside a string and a comment.
/// </summary>
public sealed class OperatorInTextAndComments {
    /// <summary>
    /// A text of two lines whose first line ends with a plus sign.
    /// </summary>
    public string Text() => @"first +
second";

    /// <summary>
    /// The sum, wrapped after a comment that ends with two ampersands.
    /// </summary>
    public int Sum(int first, int second) => first // first &&
        + second;
}