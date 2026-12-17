using NUnit.Framework;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;
using PalworldRandomizer.Presentation.Localization;

namespace ServicesTests;

/// <summary>
/// Tests of the text lookup and of its plain event for a change of language.
/// </summary>
public sealed class TextsTests {
    /// <summary>
    /// English texts for the tests.
    /// </summary>
    private const string _english = "Greeting: Hello\nOnlyEnglish: Only in English\n";

    /// <summary>
    /// German texts for the tests.
    /// </summary>
    private const string _german = "Greeting: Hallo\n";

    /// <summary>
    /// The texts of the two test languages, following <paramref name="settings"/>.
    /// </summary>
    private static Texts TestTexts(SetupSettings settings) =>
        new(settings, new Dictionary<string, string> { ["en"] = _english, ["de"] = _german });

    /// <summary>
    /// A changed language changes the text and raises the plain event once, sent by the texts.
    /// </summary>
    [Test]
    public void TextFollowsTheSelectedLanguage() {
        SetupSettings settings = new();
        Texts texts = TestTexts(settings);
        List<object?> senders = [];
        texts.LanguageChanged += (sender, _) => senders.Add(sender);
        Assert.That(texts["Greeting"], Is.EqualTo("Hello"));
        settings.Language = "de";
        Assert.That(texts["Greeting"], Is.EqualTo("Hallo"));
        Assert.That(senders, Is.EqualTo((List<object?>)[texts]));
    }

    /// <summary>
    /// Presentation's texts look a text up in the core's texts, and a changed language raises their own plain event
    /// once, sent by them.
    /// </summary>
    [Test]
    public void LocalizedTextsFollowTheSelectedLanguage() {
        SetupSettings settings = new();
        LocalizedTexts texts = new(TestTexts(settings));
        List<object?> senders = [];
        texts.LanguageChanged += (sender, _) => senders.Add(sender);
        Assert.That(texts["Greeting"], Is.EqualTo("Hello"));
        settings.Language = "de";
        Assert.That(texts["Greeting"], Is.EqualTo("Hallo"));
        Assert.That(senders, Is.EqualTo((List<object?>)[texts]));
    }

    /// <summary>
    /// A key the selected language lacks gives the English text.
    /// </summary>
    [Test]
    public void MissingTextFallsBackToEnglish() =>
        Assert.That(TestTexts(new() { Language = "de" })["OnlyEnglish"], Is.EqualTo("Only in English"));

    /// <summary>
    /// A key no language has throws.
    /// </summary>
    [Test]
    public void UnknownKeyThrows() =>
        Assert.That(() => TestTexts(new())["NoSuchKey"], Throws.TypeOf<KeyNotFoundException>());

    /// <summary>
    /// The embedded English file holds the window title.
    /// </summary>
    [Test]
    public void EmbeddedEnglishFileHoldsTheWindowTitle() =>
        Assert.That(new Texts(new(), LocaleFiles.Read())["WindowTitle"], Is.EqualTo("Palworld Randomizer"));
}