namespace PalworldRandomizer.Core.Settings;

/// <summary>
/// The settings the 2.x app kept in <c>GlobalConfig.json</c>, with the same names, order and defaults.
/// </summary>
public sealed class GlobalConfig : SettingsArea {
    /// <summary>
    /// The name of the settings file.
    /// </summary>
    public const string FileName = "GlobalConfig.json";

    /// <summary>
    /// The folder the game is installed in.
    /// </summary>
    public string InstallationDirectory {
        get;
        set => Set(ref field, value);
    } = @"C:\Program Files (x86)\Steam\steamapps\common\Palworld";

    /// <summary>
    /// The game version at the last start.
    /// </summary>
    public string GameVersion { get; set => Set(ref field, value); } = "0.0.0.0";

    /// <summary>
    /// The version of the extracted assets.
    /// </summary>
    public float AssetVersion { get; set => Set(ref field, value); }

    /// <summary>
    /// Whether older extracted files are replaced.
    /// </summary>
    public bool AutoReplaceOldFiles { get; set => Set(ref field, value); } = true;

    /// <summary>
    /// Whether the last template is restored at start.
    /// </summary>
    public bool AutoRestoreTemplate { get; set => Set(ref field, value); } = true;

    /// <summary>
    /// Whether a generation writes the output log.
    /// </summary>
    public bool OutputLog { get; set => Set(ref field, value); }

    /// <summary>
    /// Whether backups are saved and restored.
    /// </summary>
    public bool AutoSaveRestoreBackups { get; set => Set(ref field, value); } = true;

    /// <summary>
    /// Whether a generation saves its data.
    /// </summary>
    public bool AutoSaveGenerationData { get; set => Set(ref field, value); } = true;
}