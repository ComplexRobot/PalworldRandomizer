using PalworldRandomizer.Core.Settings;
using SharpYaml;

namespace PalworldRandomizer.Core.Localization;

/// <summary>
/// The interface texts of every language file, looked up in the language that the settings select.
/// </summary>
public sealed class Texts : ITexts {
    /// <summary>
    /// The texts by key, by language code.
    /// </summary>
    private readonly Dictionary<string, Dictionary<string, string>> _languages;

    /// <summary>
    /// The settings that hold the selected language.
    /// </summary>
    private readonly SetupSettings _settings;

    /// <summary>
    /// Reads the YAML text of each language in <paramref name="files"/> and follows the language of
    /// <paramref name="settings"/>.
    /// </summary>
    public Texts(SetupSettings settings, IReadOnlyDictionary<string, string> files) {
        _settings = settings;
        _languages = files.ToDictionary(file => file.Key,
            file => YamlSerializer.Deserialize<Dictionary<string, string>>(file.Value)!);
        settings.PropertyChanged += (_, _) => LanguageChanged?.Invoke(this, EventArgs.Empty);
    }

    /// <inheritdoc/>
    public event EventHandler? LanguageChanged;

    /// <inheritdoc/>
    public string this[string key] => _languages.GetValueOrDefault(_settings.Language)?.GetValueOrDefault(key)
        ?? _languages[SetupSettings.English][key];
}