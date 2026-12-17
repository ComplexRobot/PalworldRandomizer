namespace PalworldRandomizer.Core.FormatTrial;

/// <summary>
/// Holds a text, with the opening brace of the class at the end of its declaration line.
/// </summary>
public sealed class BraceControl(string text) {
    /// <summary>
    /// The text given to the constructor.
    /// </summary>
    public string Text { get; } = text;
}