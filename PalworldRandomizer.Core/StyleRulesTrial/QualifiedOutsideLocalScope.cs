namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Calls a method through <c>this.</c> inside the block where a local function of the same name hides it, and again
/// after that block, where nothing hides it.
/// </summary>
public sealed class QualifiedOutsideLocalScope {
    /// <summary>
    /// Twice the value.
    /// </summary>
    public int Doubled(int value) => value * 2;

    /// <summary>
    /// Twice the value plus the value plus one when the value is positive, and else twice the value.
    /// </summary>
    public int Adjusted(int value) {
        if (value > 0) {
            return this.Doubled(value) + Doubled(value);

            static int Doubled(int value) => value + 1;
        }

        return this.Doubled(value);
    }
}