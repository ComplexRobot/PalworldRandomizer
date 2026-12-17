namespace PalworldRandomizer.Core.NamingTrial;

/// <summary>
/// A local named in PascalCase, beside a control named in camelCase.
/// </summary>
public static class UppercaseLocalTrial {
    /// <summary>
    /// Doubles <paramref name="value"/> through a local named in PascalCase.
    /// </summary>
    /// <param name="value">The value doubled.</param>
    /// <returns>Twice <paramref name="value"/>.</returns>
    public static int WithUppercaseLocal(int value) {
        int UppercaseLocal = value * 2;
        return UppercaseLocal + 0;
    }

    /// <summary>
    /// The control: doubles <paramref name="value"/> through a local named in camelCase.
    /// </summary>
    /// <param name="value">The value doubled.</param>
    /// <returns>Twice <paramref name="value"/>.</returns>
    public static int WithCamelCaseLocal(int value) {
        int camelCaseLocal = value * 2;
        return camelCaseLocal + 0;
    }
}