using FluentIcons.Common;
using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Symbols;

/// <summary>
/// The character of each symbol the app shows, in the font <c>FluentSystemIcons-Regular.ttf</c> of Microsoft's
/// fluentui-system-icons. That font holds one glyph per symbol and size, and each symbol takes the code point of its
/// regular glyph of size 20, the design that the symbols of FluentIcons draw at every size.
/// </summary>
public sealed class SymbolCharacters : ISymbolCharacters {
    /// <inheritdoc/>
    public string Add => Character(Symbol.Add);

    /// <inheritdoc/>
    public string ArrowLeft => Character(Symbol.ArrowLeft);

    /// <inheritdoc/>
    public string ArrowMove => Character(Symbol.ArrowMove);

    /// <inheritdoc/>
    public string ArrowRight => Character(Symbol.ArrowRight);

    /// <inheritdoc/>
    public string ArrowUndo => Character(Symbol.ArrowUndo);

    /// <inheritdoc/>
    public string Checkmark => Character(Symbol.Checkmark);

    /// <inheritdoc/>
    public string ChevronDown => Character(Symbol.ChevronDown);

    /// <inheritdoc/>
    public string Dismiss => Character(Symbol.Dismiss);

    /// <inheritdoc/>
    public string Grid => Character(Symbol.Grid);

    /// <inheritdoc/>
    public string Maximize => Character(Symbol.Maximize);

    /// <inheritdoc/>
    public string Settings => Character(Symbol.Settings);

    /// <inheritdoc/>
    public string Subtract => Character(Symbol.Subtract);

    /// <inheritdoc/>
    public string PageCharacter(IPageViewModel page) => Character(page.Symbol);

    /// <inheritdoc/>
    public string TabCharacter(ITabViewModel tab) => Character(tab.Symbol);

    /// <inheritdoc/>
    public string PageChoiceCharacter(PageChoice choice) => Character(choice.Symbol);

    /// <summary>
    /// The character of <paramref name="symbol"/>: the code point of the glyph
    /// <c>ic_fluent_&lt;name&gt;_20_regular</c> in the font. Throws <see cref="ArgumentOutOfRangeException"/> for a
    /// symbol the app does not show.
    /// </summary>
    private static string Character(Symbol symbol) => symbol switch {
        Symbol.Add => "\uF109",
        Symbol.ArrowLeft => "\uF15B",
        Symbol.ArrowMove => "\uF8E5",
        Symbol.ArrowRight => "\uF181",
        Symbol.ArrowShuffle => "\uEF36",
        Symbol.ArrowUndo => "\uF199",
        Symbol.Checkmark => "\uF294",
        Symbol.ChevronDown => "\uF2A3",
        Symbol.Code => "\uF2EF",
        Symbol.Dismiss => "\uF369",
        Symbol.Grid => "\uF462",
        Symbol.Maximize => "\uE7EB",
        Symbol.Options => "\uF587",
        Symbol.Settings => "\uF6A9",
        Symbol.Subtract => "\uEBD0",
        _ => throw new ArgumentOutOfRangeException(nameof(symbol), symbol, null),
    };
}