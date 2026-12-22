using NUnit.Framework;
using PalworldRandomizer.Core.Localization;
using SkiaSharp;

namespace ServicesTests;

/// <summary>
/// Tests of the five fonts that the renderer falls back to for the language names that Inter cannot draw.
/// </summary>
public sealed class BrowserFontsTests {
    /// <summary>
    /// The start of the name under which the services tests embed each font of the folder
    /// <c>PalworldRandomizer.Browser/Fonts</c>.
    /// </summary>
    private const string _fontResourcePrefix = "BrowserFonts.";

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
        string name = new LanguageList().Read().Single(choice => choice.Code == code).Name;
        using SKTypeface typeface = LoadFont(fontFile);
        string missing = string.Concat(name.EnumerateRunes()
            .Where(character => !typeface.ContainsGlyph(character.Value)));
        Assert.That(missing, Is.Empty, $"{fontFile} lacks characters of the name {name} of the language {code}.");
    }

    /// <summary>
    /// Loads the font that the services tests embed under the file name given.
    /// </summary>
    /// <param name="fontFile">The font's file name in the folder <c>PalworldRandomizer.Browser/Fonts</c>.</param>
    /// <returns>The font.</returns>
    /// <exception cref="FileNotFoundException">The services tests embed no font of that name.</exception>
    /// <exception cref="InvalidDataException">SkiaSharp cannot read the font.</exception>
    private static SKTypeface LoadFont(string fontFile) {
        string resourceName = _fontResourcePrefix + fontFile;
        using Stream stream = typeof(BrowserFontsTests).Assembly.GetManifestResourceStream(resourceName)
            ?? throw new FileNotFoundException($"The services tests embed no font {fontFile}.");
        using var data = SKData.Create(stream);
        return SKTypeface.FromData(data) ?? throw new InvalidDataException($"SkiaSharp cannot read {fontFile}.");
    }
}