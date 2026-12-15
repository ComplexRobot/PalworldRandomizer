namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// An element that shows a text.
/// </summary>
public sealed class TextElement : Element {
    /// <summary>
    /// The text shown.
    /// </summary>
    public string Text { get; set => Set(ref field, value); } = "";
}