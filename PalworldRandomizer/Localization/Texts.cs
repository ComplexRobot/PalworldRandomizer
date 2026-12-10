using System.ComponentModel;
using PalworldRandomizer.Settings;
using SharpYaml;

namespace PalworldRandomizer.Localization;

/// <summary>
/// The interface texts of every language file, looked up in the language that the settings select.
/// </summary>
public sealed class Texts : ITexts {
    /// <summary>
    /// The code of the language every other language falls back to.
    /// </summary>
    private const string English = "en";

    /// <summary>
    /// The property name of the indexer, sent in the change notice. Avalonia refreshes a binding to an indexer only
    /// for a notice under this name.
    /// </summary>
    private const string IndexerName = "Item";

    /// <summary>
    /// The texts by key, by language code.
    /// </summary>
    private readonly Dictionary<string, Dictionary<string, string>> languages;

    /// <summary>
    /// The settings that hold the selected language.
    /// </summary>
    private readonly SetupSettings settings;

    /// <summary>
    /// Reads the YAML text of each language in <paramref name="files"/> and follows the language of
    /// <paramref name="settings"/>.
    /// </summary>
    public Texts(SetupSettings settings, IReadOnlyDictionary<string, string> files) {
        this.settings = settings;
        languages = files.ToDictionary(file => file.Key,
            file => YamlSerializer.Deserialize<Dictionary<string, string>>(file.Value)!);
        settings.PropertyChanged += (_, _) => PropertyChanged?.Invoke(this, new(IndexerName));
    }

    /// <inheritdoc/>
    public event PropertyChangedEventHandler? PropertyChanged;

    /// <inheritdoc/>
    public string this[string key] =>
        languages.GetValueOrDefault(settings.Language)?.GetValueOrDefault(key) ?? languages[English][key];
}