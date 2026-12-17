namespace PalworldRandomizer.Core.StyleTrial;

/// <summary>
/// Trims a text, through one method whose name starts in lowercase and one whose name is PascalCase.
/// </summary>
public sealed class MethodNameTrial(string text) {
    /// <summary>
    /// Returns the text without white space at either end.
    /// </summary>
    public string trimmedText() => text.Trim();

    /// <summary>
    /// Returns the text without white space at its end.
    /// </summary>
    public string TrimmedEnd() => text.TrimEnd();
}