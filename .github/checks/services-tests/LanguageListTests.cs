using Avalonia.Platform;
using NUnit.Framework;
using PalworldRandomizer.Localization;
using PalworldRandomizer.Settings;
using PalworldRandomizer.Views;

namespace ServicesTests;

/// <summary>
/// Tests of the language list in <c>Metadata/Languages.yml</c> and of the flag picture of each language.
/// </summary>
public sealed class LanguageListTests {
    /// <summary>
    /// The number of languages the selector offers.
    /// </summary>
    private const int LanguageCount = 17;

    /// <summary>
    /// The list holds every language the selector offers.
    /// </summary>
    [Test]
    public void ListHoldsEveryLanguage() => Assert.That(new LanguageList().Read(), Has.Count.EqualTo(LanguageCount));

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

    /// <summary>
    /// Avalonia's asset loader finds the flag picture of every language among the resources of the shared assembly.
    /// </summary>
    [Test]
    public void EveryLanguageHasAFlagPicture() {
        StandardAssetLoader.RegisterResUriParsers();
        StandardAssetLoader loader = new(typeof(LanguageList).Assembly);
        Assert.That(new LanguageList().Read()
            .Where(choice => !loader.Exists(FlagConverter.Address(choice.CountryCode)))
            .Select(choice => choice.CountryCode), Is.Empty);
    }
}