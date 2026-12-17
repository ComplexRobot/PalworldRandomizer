using NUnit.Framework;
using PalworldRandomizer.Core.Localization;
using PalworldRandomizer.Core.Settings;

namespace ServicesTests;

/// <summary>
/// Tests of the language list in <c>Metadata/Languages.yml</c>.
/// </summary>
public sealed class LanguageListTests {
    /// <summary>
    /// The number of languages the selector offers.
    /// </summary>
    private const int _languageCount = 17;

    /// <summary>
    /// The list holds every language the selector offers.
    /// </summary>
    [Test]
    public void ListHoldsEveryLanguage() => Assert.That(new LanguageList().Read(), Has.Count.EqualTo(_languageCount));

    /// <summary>
    /// No language code is in the list twice.
    /// </summary>
    [Test]
    public void NoCodeIsListedTwice() =>
        Assert.That(new LanguageList().Read().Select(choice => choice.Code), Is.Unique);

    /// <summary>
    /// The list holds English, the language that the app starts in and falls back to.
    /// </summary>
    [Test]
    public void ListHoldsEnglish() =>
        Assert.That(new LanguageList().Read().Select(choice => choice.Code), Has.Member(SetupSettings.English));

    /// <summary>
    /// Every language has a name.
    /// </summary>
    [Test]
    public void EveryLanguageHasAName() =>
        Assert.That(new LanguageList().Read().Select(choice => choice.Name), Has.All.Not.Empty);
}