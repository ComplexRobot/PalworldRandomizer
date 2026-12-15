using NUnit.Framework;
using PalworldRandomizer.Core.Settings;

namespace ServicesTests;

/// <summary>
/// Tests of the settings store on files in a temporary folder.
/// </summary>
public sealed class SettingsStoreTests {
    /// <summary>
    /// The text of a <c>GlobalConfig.json</c> as the 2.x app wrote it.
    /// </summary>
    private const string LegacyGlobalConfig = """
        {
          "InstallationDirectory": "D:\\SteamLibrary\\steamapps\\common\\Palworld",
          "GameVersion": "v0.6.8.71489",
          "AssetVersion": 11.0,
          "AutoReplaceOldFiles": true,
          "AutoRestoreTemplate": true,
          "OutputLog": false,
          "AutoSaveRestoreBackups": true,
          "AutoSaveGenerationData": true
        }
        """;

    /// <summary>
    /// The folder in the temporary folder that holds the settings folder of the running test.
    /// </summary>
    private string testFolder = "";

    /// <summary>
    /// The settings folder of the running test.
    /// </summary>
    private string folder = "";

    /// <summary>
    /// Picks new paths for the folders of the test without creating them. The storage creates them.
    /// </summary>
    [SetUp]
    public void PickFolderPaths() {
        testFolder = Path.Combine(Path.GetTempPath(), Path.GetRandomFileName());
        folder = Path.Combine(testFolder, "Config");
    }

    /// <summary>
    /// Deletes the folder of the test with the settings folder in it.
    /// </summary>
    [TearDown]
    public void DeleteFolder() => Directory.Delete(testFolder, true);

    /// <summary>
    /// A store on the folder of the test.
    /// </summary>
    private SettingsStore Store() => new(new FileSettingsStorage(folder));

    /// <summary>
    /// Without a file the settings have their defaults, and nothing is written.
    /// </summary>
    [Test]
    public void MissingFileGivesDefaults() {
        Assert.That(Store().Load<SetupSettings>(SetupSettings.FileName).Language, Is.EqualTo("en"));
        Assert.That(Directory.GetFiles(folder), Is.Empty);
    }

    /// <summary>
    /// A changed setting is in the file at once, and a second store reads it back.
    /// </summary>
    [Test]
    public void ChangedSettingIsRestored() {
        Store().Load<SetupSettings>(SetupSettings.FileName).Language = "de";
        Assert.That(File.Exists(Path.Combine(folder, SetupSettings.FileName)), Is.True);
        Assert.That(Store().Load<SetupSettings>(SetupSettings.FileName).Language, Is.EqualTo("de"));
    }

    /// <summary>
    /// A file that is empty or holds <c>null</c> gives the defaults and is reported once by its name.
    /// </summary>
    [TestCase("")]
    [TestCase("null")]
    public void FileWithoutSettingsIsUnreadable(string text) {
        SettingsStore store = Store();
        List<string> unreadable = [];
        store.Unreadable += (_, name) => unreadable.Add(name);
        File.WriteAllText(Path.Combine(folder, SetupSettings.FileName), text);
        Assert.That(store.Load<SetupSettings>(SetupSettings.FileName).Language, Is.EqualTo("en"));
        Assert.That(unreadable, Is.EqualTo((string[])[SetupSettings.FileName]));
    }

    /// <summary>
    /// The 2.x file is read with its values, and written back with the same text.
    /// </summary>
    [Test]
    public void LegacyGlobalConfigRoundTrips() {
        string path = Path.Combine(folder, GlobalConfig.FileName);
        Directory.CreateDirectory(folder);
        File.WriteAllText(path, LegacyGlobalConfig);
        GlobalConfig config = Store().Load<GlobalConfig>(GlobalConfig.FileName);
        Assert.That(config.InstallationDirectory, Is.EqualTo(@"D:\SteamLibrary\steamapps\common\Palworld"));
        Assert.That(config.GameVersion, Is.EqualTo("v0.6.8.71489"));
        Assert.That(config.AssetVersion, Is.EqualTo(11f));
        config.OutputLog = true;
        Assert.That(File.ReadAllText(path), Is.Not.EqualTo(LegacyGlobalConfig));
        config.OutputLog = false;
        Assert.That(File.ReadAllText(path), Is.EqualTo(LegacyGlobalConfig));
    }
}