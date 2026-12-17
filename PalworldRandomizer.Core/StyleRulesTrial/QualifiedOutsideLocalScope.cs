namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Reads a field through <c>this.</c> where a local of the same name exists only in another block.
/// </summary>
public sealed class QualifiedOutsideLocalScope {
    /// <summary>
    /// The count that <see cref="Reset"/> sets.
    /// </summary>
    private int count;

    /// <summary>
    /// Sets the count, whose parameter hides the field.
    /// </summary>
    public void Reset(int count) => this.count = count;

    /// <summary>
    /// The amount plus one when it is positive, or else the count plus the amount.
    /// </summary>
    public int Sum(int amount) {
        if (amount > 0) {
            int count = amount;
            return count + 1;
        }

        return this.count + amount;
    }
}