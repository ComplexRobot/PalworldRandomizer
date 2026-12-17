namespace PalworldRandomizer.Core.FormatTrial;

/// <summary>
/// Holds a text, with the opening brace of the class on its own line.
/// </summary>
public sealed class BraceTrial(string text)
{
    /// <summary>
    /// The text given to the constructor.
    /// </summary>
    public string Text { get; } = text;
}