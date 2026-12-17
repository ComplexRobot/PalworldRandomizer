namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// The extension method that <see cref="QualificationNeeded"/> calls through <c>this.</c>.
/// </summary>
public static class QualificationNeededExtensions {
    /// <summary>
    /// Three times the count of the value.
    /// </summary>
    public static int Tripled(this QualificationNeeded value) => value.Doubled() / 2 * 3;
}