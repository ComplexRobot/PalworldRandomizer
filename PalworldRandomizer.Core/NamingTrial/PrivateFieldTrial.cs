namespace PalworldRandomizer.Core.NamingTrial;

/// <summary>
/// A private field named without the leading underscore, beside a control named with it.
/// </summary>
public sealed class PrivateFieldTrial {
    /// <summary>
    /// The private field named without the leading underscore.
    /// </summary>
    private readonly int fieldWithoutUnderscore = 1;

    /// <summary>
    /// The control, a private field named with the leading underscore.
    /// </summary>
    private readonly int _fieldWithUnderscore = 2;

    /// <summary>
    /// The sum of both fields.
    /// </summary>
    public int Sum => fieldWithoutUnderscore + _fieldWithUnderscore;
}