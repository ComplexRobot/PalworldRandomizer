using Avalonia.Platform;
using NUnit.Framework;
using PalworldRandomizer.Localization;
using PalworldRandomizer.Views;

namespace ShellTests;

/// <summary>
/// Tests of the flag picture of each language in the language list.
/// </summary>
public sealed class FlagPictureTests {
    /// <summary>
    /// Avalonia's asset loader finds the flag picture of every language among the resources of the assembly that holds
    /// the element renderer.
    /// </summary>
    [Test]
    public void EveryLanguageHasAFlagPicture() {
        StandardAssetLoader.RegisterResUriParsers();
        StandardAssetLoader loader = new(typeof(ElementRenderer).Assembly);
        Assert.That(new LanguageList().Read()
            .Where(choice => !loader.Exists(ShellTestData.FlagAddress(choice.CountryCode)))
            .Select(choice => choice.CountryCode), Is.Empty);
    }
}