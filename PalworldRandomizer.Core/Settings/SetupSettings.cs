namespace PalworldRandomizer.Core.Settings;

/// <summary>
/// The settings of the Setup area, kept in <c>Setup.json</c>.
/// </summary>
public sealed class SetupSettings : SettingsArea {
    /// <summary>
    /// The name of the settings file.
    /// </summary>
    public const string FileName = "Setup.json";

    /// <summary>
    /// The code of English, the language selected until the user chooses another and the one whose texts stand in
    /// for those another language lacks.
    /// </summary>
    public const string English = "en";

    /// <summary>
    /// The code of the selected language, as <c>Metadata/Languages.yml</c> lists it.
    /// </summary>
    public string Language { get; set => Set(ref field, value); } = English;
}