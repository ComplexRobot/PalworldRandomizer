using PalworldRandomizer.Presentation.ViewModels;

namespace PalworldRandomizer.Presentation.Symbols;

/// <summary>
/// The character of each symbol a UI shows, in the Fluent symbol font, so that no UI names the symbol type of
/// FluentIcons.Common.
/// </summary>
public interface ISymbolCharacters {
    /// <summary>
    /// The character of the symbol Add.
    /// </summary>
    string Add { get; }

    /// <summary>
    /// The character of the symbol ArrowLeft.
    /// </summary>
    string ArrowLeft { get; }

    /// <summary>
    /// The character of the symbol ArrowMove.
    /// </summary>
    string ArrowMove { get; }

    /// <summary>
    /// The character of the symbol ArrowRight.
    /// </summary>
    string ArrowRight { get; }

    /// <summary>
    /// The character of the symbol ArrowUndo.
    /// </summary>
    string ArrowUndo { get; }

    /// <summary>
    /// The character of the symbol Checkmark.
    /// </summary>
    string Checkmark { get; }

    /// <summary>
    /// The character of the symbol ChevronDown.
    /// </summary>
    string ChevronDown { get; }

    /// <summary>
    /// The character of the symbol Dismiss.
    /// </summary>
    string Dismiss { get; }

    /// <summary>
    /// The character of the symbol Grid.
    /// </summary>
    string Grid { get; }

    /// <summary>
    /// The character of the symbol Maximize.
    /// </summary>
    string Maximize { get; }

    /// <summary>
    /// The character of the symbol Settings.
    /// </summary>
    string Settings { get; }

    /// <summary>
    /// The character of the symbol Subtract.
    /// </summary>
    string Subtract { get; }

    /// <summary>
    /// The character of the symbol of <paramref name="page"/>.
    /// </summary>
    string PageCharacter(IPageViewModel page);

    /// <summary>
    /// The character of the symbol of <paramref name="tab"/>.
    /// </summary>
    string TabCharacter(ITabViewModel tab);

    /// <summary>
    /// The character of the symbol of <paramref name="choice"/>.
    /// </summary>
    string PageChoiceCharacter(PageChoice choice);
}