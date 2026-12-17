namespace PalworldRandomizer.Core.EditorConfigTrial;

/// <summary>
/// Calls one method with and without <c>this.</c>.
/// </summary>
public sealed class QualifiedMethod {
    /// <summary>
    /// Twice the value.
    /// </summary>
    public int Doubled(int value) => value * 2;

    /// <summary>
    /// Twice the value, called through <c>this.</c>.
    /// </summary>
    public int Qualified(int value) => this.Doubled(value);

    /// <summary>
    /// Twice the value, called without <c>this.</c>.
    /// </summary>
    public int Unqualified(int value) => Doubled(value);
}