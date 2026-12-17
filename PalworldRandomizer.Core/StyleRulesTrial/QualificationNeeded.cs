namespace PalworldRandomizer.Core.StyleRulesTrial;

/// <summary>
/// Reaches its members through <c>this.</c> only where a local function of the same name hides them, or for an
/// extension method.
/// </summary>
public sealed class QualificationNeeded(int count) {
    /// <summary>
    /// The count given at construction.
    /// </summary>
    public int Count { get; } = count;

    /// <summary>
    /// Twice the count.
    /// </summary>
    public int Doubled() => Count * 2;

    /// <summary>
    /// The count and twice the count, each read past a local function of the same name, plus the one that each of
    /// those local functions gives, plus the length of the name of this type.
    /// </summary>
    public int Total() {
        return this.Count + this.Doubled() + Count() + Doubled() + this.NameLength();

        static int Count() => 1;

        static int Doubled() => 1;
    }
}