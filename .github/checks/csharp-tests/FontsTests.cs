using System.Text.RegularExpressions;
using NUnit.Framework;
using SkiaSharp;

namespace CSharpTests;

/// <summary>
/// Tests of the fonts of the renderer that are cut to the characters that the app draws with them: the five that it
/// falls back to for the language names that Inter cannot draw, and the one of the symbols.
/// </summary>
public sealed class FontsTests {
    /// <summary>
    /// The start of the name under which the C# tests embed each font of the folder
    /// <c>PalworldRandomizer.DomRenderer/Fonts</c>.
    /// </summary>
    private const string _fontResourcePrefix = "Fonts.";

    /// <summary>
    /// The name under which the C# tests embed the module that names the character of each symbol.
    /// </summary>
    private const string _symbolResource = "SymbolText.tsx";

    /// <summary>
    /// The line of a symbol in that module: its name and the literal of its character.
    /// </summary>
    private const string _symbolLine = "^    \\w+: \"(.*)\",$";

    /// <summary>
    /// The font file given holds a glyph for every character of the name of the language given.
    /// </summary>
    /// <param name="code">The language's code in the language list.</param>
    /// <param name="fontFile">The file name of the font that draws the language's name.</param>
    [TestCase("zh-Hans", "NotoSansSC.ttf")]
    [TestCase("zh-Hant", "NotoSansTC.ttf")]
    [TestCase("ja", "NotoSansJP.ttf")]
    [TestCase("ko", "NotoSansKR.ttf")]
    [TestCase("th", "NotoSansThai.ttf")]
    public void FontHoldsEveryCharacterOfTheName(string code, string fontFile) {
        string name = LanguageList.Read().Single(choice => choice.Code == code).Name;
        Assert.That(MissingCharacters(fontFile, name), Is.Empty,
            $"{fontFile} lacks characters of the name {name} of the language {code}.");
    }

    /// <summary>
    /// The symbol font holds a glyph for every symbol that the renderer names.
    /// </summary>
    [Test]
    public void SymbolFontHoldsEverySymbol() {
        using StreamReader reader = new(OpenResource(_symbolResource));
        string symbols = string.Concat(Regex.Matches(reader.ReadToEnd(), _symbolLine, RegexOptions.Multiline)
            .Select(line => Regex.Unescape(line.Groups[1].Value)));
        Assert.That(symbols, Is.Not.Empty);
        Assert.That(MissingCharacters("FluentSystemIcons-Regular.ttf", symbols), Is.Empty,
            "The symbol font lacks symbols. Fonts/make_fonts.py makes it anew.");
    }

    /// <summary>
    /// The code points of the characters of <paramref name="text"/> for which the font holds no glyph.
    /// </summary>
    /// <param name="fontFile">The font's file name.</param>
    /// <param name="text">The text.</param>
    /// <returns>The code points in hexadecimal digits.</returns>
    private static string[] MissingCharacters(string fontFile, string text) {
        using SKTypeface typeface = LoadFont(fontFile);
        return [.. text.EnumerateRunes()
            .Where(character => !typeface.ContainsGlyph(character.Value))
            .Select(character => $"U+{character.Value:X4}")];
    }

    /// <summary>
    /// Loads the font that the C# tests embed under the file name given.
    /// </summary>
    /// <param name="fontFile">The font's file name.</param>
    /// <returns>The font.</returns>
    /// <exception cref="FileNotFoundException">The C# tests embed no font of that name.</exception>
    /// <exception cref="InvalidDataException">SkiaSharp cannot read the font.</exception>
    private static SKTypeface LoadFont(string fontFile) {
        using Stream stream = OpenResource(_fontResourcePrefix + fontFile);
        using var data = SKData.Create(stream);
        return SKTypeface.FromData(data) ?? throw new InvalidDataException($"SkiaSharp cannot read {fontFile}.");
    }

    /// <summary>
    /// Opens the file that the C# tests embed under the name given.
    /// </summary>
    /// <param name="name">The name of the embedded file.</param>
    /// <returns>The stream of the file.</returns>
    /// <exception cref="FileNotFoundException">The C# tests embed no file of that name.</exception>
    private static Stream OpenResource(string name) =>
        typeof(FontsTests).Assembly.GetManifestResourceStream(name)
            ?? throw new FileNotFoundException($"The C# tests embed no file {name}.");
}