using NUnit.Framework;
using PalworldRandomizer.Presentation.Symbols;
using PalworldRandomizer.Presentation.ViewModels;

namespace ServicesTests;

/// <summary>
/// Tests of the character each symbol takes in Microsoft's font <c>FluentSystemIcons-Regular.ttf</c>. Each expected
/// character is the code point that the font's character map gives the glyph <c>ic_fluent_&lt;name&gt;_20_regular</c>.
/// </summary>
public sealed class SymbolCharactersTests {
    /// <summary>
    /// Each symbol that the markup fixes takes the code point of its glyph in the font.
    /// </summary>
    [TestCaseSource(nameof(FixedSymbols))]
    public void FixedSymbolTakesItsCharacter(Func<ISymbolCharacters, string> readCharacter, string expected) =>
        Assert.That(readCharacter(new SymbolCharacters()), Is.EqualTo(expected));

    /// <summary>
    /// The choice of each page of the app takes the code point of its page's symbol in the font.
    /// </summary>
    [TestCaseSource(nameof(AppPages))]
    public void PageChoiceTakesItsCharacter(AppPage appPage, string expected) {
        PageChoice choice = new(appPage, appPage.NameKey, appPage.DescriptionKey, appPage.Symbol);
        Assert.That(new SymbolCharacters().PageChoiceCharacter(choice), Is.EqualTo(expected));
    }

    /// <summary>
    /// The 12 symbols that the app fixes, each with the member that reads its character and the character expected.
    /// </summary>
    private static IEnumerable<TestCaseData> FixedSymbols() => [
        FixedSymbol(nameof(ISymbolCharacters.Add), characters => characters.Add, "\uF109"),
        FixedSymbol(nameof(ISymbolCharacters.ArrowLeft), characters => characters.ArrowLeft, "\uF15B"),
        FixedSymbol(nameof(ISymbolCharacters.ArrowMove), characters => characters.ArrowMove, "\uF8E5"),
        FixedSymbol(nameof(ISymbolCharacters.ArrowRight), characters => characters.ArrowRight, "\uF181"),
        FixedSymbol(nameof(ISymbolCharacters.ArrowUndo), characters => characters.ArrowUndo, "\uF199"),
        FixedSymbol(nameof(ISymbolCharacters.Checkmark), characters => characters.Checkmark, "\uF294"),
        FixedSymbol(nameof(ISymbolCharacters.ChevronDown), characters => characters.ChevronDown, "\uF2A3"),
        FixedSymbol(nameof(ISymbolCharacters.Dismiss), characters => characters.Dismiss, "\uF369"),
        FixedSymbol(nameof(ISymbolCharacters.Grid), characters => characters.Grid, "\uF462"),
        FixedSymbol(nameof(ISymbolCharacters.Maximize), characters => characters.Maximize, "\uE7EB"),
        FixedSymbol(nameof(ISymbolCharacters.Settings), characters => characters.Settings, "\uF6A9"),
        FixedSymbol(nameof(ISymbolCharacters.Subtract), characters => characters.Subtract, "\uEBD0"),
    ];

    /// <summary>
    /// The case of the fixed symbol <paramref name="name"/>, whose character <paramref name="readCharacter"/> reads.
    /// </summary>
    private static TestCaseData FixedSymbol(string name, Func<ISymbolCharacters, string> readCharacter,
        string expected) => new TestCaseData(readCharacter, expected).SetArgDisplayNames(name);

    /// <summary>
    /// Every page of the app, each with the character of its symbol in the font.
    /// </summary>
    private static IEnumerable<TestCaseData> AppPages() => [
        AppPageCase(AppPage.RandomizerSettings, "\uF587"),
        AppPageCase(AppPage.RandomizerGenerate, "\uEF36"),
        AppPageCase(AppPage.SpawnEditor, "\uF2EF"),
        AppPageCase(AppPage.Settings, "\uF6A9"),
    ];

    /// <summary>
    /// The case of <paramref name="appPage"/>, whose symbol takes <paramref name="expected"/>.
    /// </summary>
    private static TestCaseData AppPageCase(AppPage appPage, string expected) =>
        new TestCaseData(appPage, expected).SetArgDisplayNames(appPage.NameKey);
}