namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Reaches its members through <c>this.</c> only where a parameter, a lambda parameter or a local function of the same
/// name hides them, or for an extension method.
/// </summary>
public sealed class QualificationNeeded {
    /// <summary>
    /// The count that <see cref="Reset"/> sets.
    /// </summary>
    private int count;

    /// <summary>
    /// Sets the count, whose parameter hides the field.
    /// </summary>
    public void Reset(int count) => this.count = count;

    /// <summary>
    /// The count plus each value, whose lambda parameter hides the field.
    /// </summary>
    public IEnumerable<int> Added(IEnumerable<int> values) => values.Select(count => this.count + count);

    /// <summary>
    /// Twice the count, plus the two of the local function of the same name, plus three times the count.
    /// </summary>
    public int Total() {
        return this.Doubled() + Doubled() + this.Tripled();

        static int Doubled() => 2;
    }

    /// <summary>
    /// Twice the count.
    /// </summary>
    public int Doubled() => count * 2;
}