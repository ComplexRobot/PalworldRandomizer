using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;

namespace CSharpTests;

/// <summary>
/// Tests of the list of settings in Settings.yaml.
/// </summary>
public sealed class SettingsMetadataTests {
    /// <summary>
    /// The settings are those of version 2.16.6 without its seven hidden ones, and <c>SpawnAdditionalSymbols</c>.
    /// </summary>
    [Test]
    public void NoHiddenSettingOfTheReleasedVersionExists() {
        IEnumerable<string> names = new SettingsMetadata().Defaults().Values.Keys;
        Assert.That(names.Count(), Is.EqualTo(117));
        Assert.That(names.Where(name => name.EndsWith("DamageCap", StringComparison.Ordinal)
            || name.StartsWith("RandomizeHumanBoss", StringComparison.Ordinal) || name == "MinOneCountSolo"), Is.Empty);
    }
}