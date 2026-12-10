namespace PalworldRandomizer.Settings;

/// <summary>
/// The settings of the Setup area, kept in <c>Setup.json</c>.
/// </summary>
public sealed class SetupSettings : SettingsArea {
    /// <summary>
    /// The name of the settings file.
    /// </summary>
    public const string FileName = "Setup.json";

    /// <summary>
    /// The code of the selected language, which is the name of its file in <c>Metadata/Locales</c>.
    /// </summary>
    public string Language { get; set => Set(ref field, value); } = "en";
}