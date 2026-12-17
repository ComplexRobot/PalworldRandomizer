namespace PalworldRandomizer.Core.NamingTrial;

/// <summary>
/// A method named in lowercase, beside a control named in PascalCase.
/// </summary>
public static class LowercaseMethodTrial {
    /// <summary>
    /// The method named in lowercase.
    /// </summary>
    /// <returns>One.</returns>
    public static int lowercaseMethod() => 1;

    /// <summary>
    /// The control, named in PascalCase.
    /// </summary>
    /// <returns>Two.</returns>
    public static int PascalCaseMethod() => 2;
}