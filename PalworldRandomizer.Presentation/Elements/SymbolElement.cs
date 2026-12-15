namespace PalworldRandomizer.Presentation.Elements;

/// <summary>
/// An element that shows one symbol of the Fluent symbol font.
/// </summary>
public sealed class SymbolElement : Element {
    /// <summary>
    /// The character of the symbol in the font, as <see cref="Symbols.ISymbolCharacters"/> gives it.
    /// </summary>
    public string Character { get; set => Set(ref field, value); } = "";
}