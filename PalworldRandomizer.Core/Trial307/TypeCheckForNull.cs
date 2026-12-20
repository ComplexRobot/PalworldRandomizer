namespace PalworldRandomizer.Core.Trial307;

/// <summary>
/// Plants IDE0150 (.editorconfig L171): a type check that only checks for null.
/// </summary>
public static class TypeCheckForNull {
    /// <summary>
    /// Returns whether the text is not null.
    /// </summary>
    /// <param name="text">The text to check.</param>
    /// <returns>True when the text is not null.</returns>
    public static bool IsPresent(string? text) => text is string;
}