namespace PalworldRandomizer.Core.NamingTrial;

/// <summary>
/// A parameter named in PascalCase, beside a control named in camelCase.
/// </summary>
public static class UppercaseParameterTrial {
    /// <summary>
    /// Returns its parameter, which is named in PascalCase.
    /// </summary>
    /// <param name="UppercaseParameter">The value returned.</param>
    /// <returns><paramref name="UppercaseParameter"/>.</returns>
    public static int WithUppercaseParameter(int UppercaseParameter) => UppercaseParameter;

    /// <summary>
    /// The control: returns its parameter, which is named in camelCase.
    /// </summary>
    /// <param name="camelCaseParameter">The value returned.</param>
    /// <returns><paramref name="camelCaseParameter"/>.</returns>
    public static int WithCamelCaseParameter(int camelCaseParameter) => camelCaseParameter;
}