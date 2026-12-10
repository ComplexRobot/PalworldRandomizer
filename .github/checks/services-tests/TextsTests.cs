using NUnit.Framework;
using PalworldRandomizer.Localization;
using PalworldRandomizer.Settings;

namespace ServicesTests;

/// <summary>
/// Tests of the text lookup.
/// </summary>
public sealed class TextsTests {
    /// <summary>
    /// English texts for the tests.
    /// </summary>
    private const string English = "Greeting: Hello\nOnlyEnglish: Only in English\n";

    /// <summary>
    /// German texts for the tests.
    /// </summary>
    private const string German = "Greeting: Hallo\n";

    /// <summary>
    /// The texts of the two test languages, following <paramref name="settings"/>.
    /// </summary>
    private static Texts TestTexts(SetupSettings settings) =>
        new(settings, new Dictionary<string, string> { ["en"] = English, ["de"] = German });

    /// <summary>
    /// A changed language changes the text and raises the change notice named Item.
    /// </summary>
    [Test]
    public void TextFollowsTheSelectedLanguage() {
        SetupSettings settings = new();
        Texts texts = TestTexts(settings);
        List<string?> changes = [];
        texts.PropertyChanged += (_, change) => changes.Add(change.PropertyName);
        Assert.That(texts["Greeting"], Is.EqualTo("Hello"));
        settings.Language = "de";
        Assert.That(texts["Greeting"], Is.EqualTo("Hallo"));
        Assert.That(changes, Is.EqualTo((List<string?>)["Item"]));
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