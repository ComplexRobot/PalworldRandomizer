namespace PalworldRandomizer.Core.NamingTrial;

/// <summary>
/// A private constant named in PascalCase, beside a control named in camelCase with the leading underscore.
/// </summary>
public static class PrivateConstantTrial {
    /// <summary>
    /// The private constant named in PascalCase.
    /// </summary>
    private const int PascalCaseConstant = 3;

    /// <summary>
    /// The control, a private constant named in camelCase with the leading underscore.
    /// </summary>
    private const int _underscoreConstant = 4;

    /// <summary>
    /// The sum of both constants.
    /// </summary>
    public static int Sum => PascalCaseConstant + _underscoreConstant;
}