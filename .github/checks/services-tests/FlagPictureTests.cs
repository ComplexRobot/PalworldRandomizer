using NUnit.Framework;
using PalworldRandomizer.Core.Localization;

namespace ServicesTests;

/// <summary>
/// Tests of the flag picture of each language in the language list.
/// </summary>
public sealed class FlagPictureTests {
    /// <summary>
    /// The renderer's folder of flag pictures, whose files the services tests embed by name, holds the picture of
    /// every language.
    /// </summary>
    [Test]
    public void EveryLanguageHasAFlagPicture() {
        HashSet<string> pictures = [.. typeof(FlagPictureTests).Assembly.GetManifestResourceNames()];
        Assert.That(new LanguageList().Read()
            .Where(choice => !pictures.Contains($"Flags/{choice.CountryCode}.png"))
            .Select(choice => choice.CountryCode), Is.Empty);
    }
}